"""
Label Generation for ML Training
Uses triple-barrier method for non-overlapping event labels
"""
import pandas as pd
import numpy as np
from typing import Tuple, Optional
from datetime import timedelta


class TripleBarrierLabeler:
    """
    Generate labels using triple-barrier method

    For each entry point:
    - Upper barrier: Take profit target
    - Lower barrier: Stop loss target
    - Vertical barrier: Time limit

    Label = 1 if upper barrier hit first (win)
    Label = 0 if lower barrier hit first (loss)
    Label = 0.5 if time limit hit first (neutral)
    """

    def __init__(
        self,
        profit_target_pct: float = 5.0,
        stop_loss_pct: float = 2.0,
        time_limit_bars: int = 100
    ):
        """
        Args:
            profit_target_pct: Take profit percentage (e.g., 5.0 for 5%)
            stop_loss_pct: Stop loss percentage (e.g., 2.0 for 2%)
            time_limit_bars: Maximum holding period in bars
        """
        self.profit_target_pct = profit_target_pct
        self.stop_loss_pct = stop_loss_pct
        self.time_limit_bars = time_limit_bars

    def generate_labels(
        self,
        data: pd.DataFrame,
        side: str = 'long'
    ) -> pd.DataFrame:
        """
        Generate labels for the data

        Args:
            data: DataFrame with OHLC data
            side: 'long' or 'short'

        Returns:
            DataFrame with labels column
        """
        df = data.copy()

        labels = []
        exit_bars = []
        returns = []

        for i in range(len(df) - self.time_limit_bars):
            entry_price = df.iloc[i]['close']

            # Calculate barriers
            if side == 'long':
                upper_barrier = entry_price * (1 + self.profit_target_pct / 100)
                lower_barrier = entry_price * (1 - self.stop_loss_pct / 100)
            else:  # short
                upper_barrier = entry_price * (1 - self.profit_target_pct / 100)
                lower_barrier = entry_price * (1 + self.stop_loss_pct / 100)

            # Look ahead to find which barrier is hit first
            label, exit_bar, ret = self._find_first_barrier(
                df.iloc[i:i+self.time_limit_bars+1],
                entry_price,
                upper_barrier,
                lower_barrier,
                side
            )

            labels.append(label)
            exit_bars.append(exit_bar)
            returns.append(ret)

        # Fill remaining rows with NaN
        labels.extend([np.nan] * self.time_limit_bars)
        exit_bars.extend([np.nan] * self.time_limit_bars)
        returns.extend([np.nan] * self.time_limit_bars)

        df['label'] = labels
        df['exit_bar'] = exit_bars
        df['label_return'] = returns

        return df

    def _find_first_barrier(
        self,
        data: pd.DataFrame,
        entry_price: float,
        upper_barrier: float,
        lower_barrier: float,
        side: str
    ) -> Tuple[float, int, float]:
        """
        Find which barrier is hit first

        Returns:
            (label, exit_bar_index, return_pct)
        """
        for idx, row in enumerate(data.itertuples()):
            if idx == 0:
                continue  # Skip entry bar

            if side == 'long':
                # Check if upper barrier hit (profit)
                if row.high >= upper_barrier:
                    ret = (upper_barrier - entry_price) / entry_price * 100
                    return (1.0, idx, ret)
                # Check if lower barrier hit (loss)
                if row.low <= lower_barrier:
                    ret = (lower_barrier - entry_price) / entry_price * 100
                    return (0.0, idx, ret)
            else:  # short
                # Check if upper barrier hit (profit for short)
                if row.low <= upper_barrier:
                    ret = (entry_price - upper_barrier) / entry_price * 100
                    return (1.0, idx, ret)
                # Check if lower barrier hit (loss for short)
                if row.high >= lower_barrier:
                    ret = (entry_price - lower_barrier) / entry_price * 100
                    return (0.0, idx, ret)

        # Time limit hit (vertical barrier)
        exit_price = data.iloc[-1]['close']
        if side == 'long':
            ret = (exit_price - entry_price) / entry_price * 100
        else:
            ret = (entry_price - exit_price) / entry_price * 100

        # Neutral label if time limit hit
        label = 0.5 if abs(ret) < 1.0 else (1.0 if ret > 0 else 0.0)

        return (label, len(data) - 1, ret)

    def get_balanced_samples(
        self,
        data: pd.DataFrame,
        max_imbalance_ratio: float = 2.0
    ) -> pd.DataFrame:
        """
        Balance positive and negative samples

        Args:
            data: DataFrame with labels
            max_imbalance_ratio: Maximum ratio of majority/minority class

        Returns:
            Balanced DataFrame
        """
        df = data.dropna(subset=['label']).copy()

        # Count classes
        positive = (df['label'] == 1.0).sum()
        negative = (df['label'] == 0.0).sum()
        neutral = (df['label'] == 0.5).sum()

        print(f"Label distribution: Positive={positive}, Negative={negative}, Neutral={neutral}")

        # Calculate imbalance
        if positive > negative * max_imbalance_ratio:
            # Downsample positive
            positive_samples = df[df['label'] == 1.0].sample(n=int(negative * max_imbalance_ratio))
            negative_samples = df[df['label'] == 0.0]
            neutral_samples = df[df['label'] == 0.5]
            df = pd.concat([positive_samples, negative_samples, neutral_samples])
        elif negative > positive * max_imbalance_ratio:
            # Downsample negative
            positive_samples = df[df['label'] == 1.0]
            negative_samples = df[df['label'] == 0.0].sample(n=int(positive * max_imbalance_ratio))
            neutral_samples = df[df['label'] == 0.5]
            df = pd.concat([positive_samples, negative_samples, neutral_samples])

        # Shuffle
        df = df.sample(frac=1.0).reset_index(drop=True)

        print(f"Balanced distribution: {(df['label']==1.0).sum()} positive, {(df['label']==0.0).sum()} negative")

        return df

    def filter_overlapping_events(
        self,
        data: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Remove overlapping events to prevent data leakage

        Args:
            data: DataFrame with labels and exit_bar columns

        Returns:
            DataFrame with non-overlapping events only
        """
        df = data.dropna(subset=['label', 'exit_bar']).copy()

        non_overlapping = []
        last_exit_idx = -1

        for idx, row in df.iterrows():
            if idx > last_exit_idx:
                non_overlapping.append(idx)
                last_exit_idx = idx + int(row['exit_bar'])

        filtered_df = df.loc[non_overlapping].copy()

        print(f"Filtered overlapping events: {len(df)} -> {len(filtered_df)} samples")

        return filtered_df


class MetaLabeler:
    """
    Meta-labeling: Predict trade sizing (0 to 1) instead of direction

    Assumes primary model already predicted direction.
    This model predicts: "How confident should we be in this signal?"
    """

    def __init__(
        self,
        profit_threshold_pct: float = 3.0,
        time_limit_bars: int = 50
    ):
        """
        Args:
            profit_threshold_pct: Minimum profit to consider "good" signal
            time_limit_bars: Maximum holding period
        """
        self.profit_threshold_pct = profit_threshold_pct
        self.time_limit_bars = time_limit_bars

    def generate_meta_labels(
        self,
        data: pd.DataFrame,
        primary_signal_col: str = 'signal'
    ) -> pd.DataFrame:
        """
        Generate meta-labels (bet sizing)

        Args:
            data: DataFrame with primary signal column
            primary_signal_col: Column with primary signal (1=long, -1=short, 0=neutral)

        Returns:
            DataFrame with meta_label column (0 to 1 representing position size)
        """
        df = data.copy()

        meta_labels = []

        for i in range(len(df) - self.time_limit_bars):
            signal = df.iloc[i][primary_signal_col]

            if signal == 0:
                meta_labels.append(0.0)
                continue

            entry_price = df.iloc[i]['close']
            side = 'long' if signal > 0 else 'short'

            # Calculate achieved return
            future_prices = df.iloc[i+1:i+self.time_limit_bars+1]['close'].values

            if side == 'long':
                returns = (future_prices - entry_price) / entry_price * 100
                max_return = returns.max()
            else:
                returns = (entry_price - future_prices) / entry_price * 100
                max_return = returns.max()

            # Meta-label: How much to bet on this signal?
            # 1.0 if achieved return >= threshold
            # 0.0 if achieved return <= 0
            # Linear between 0 and threshold
            if max_return >= self.profit_threshold_pct:
                meta_label = 1.0
            elif max_return <= 0:
                meta_label = 0.0
            else:
                meta_label = max_return / self.profit_threshold_pct

            meta_labels.append(meta_label)

        # Fill remaining
        meta_labels.extend([np.nan] * self.time_limit_bars)

        df['meta_label'] = meta_labels

        return df
