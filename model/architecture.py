"""WiFall Watch — CNN-LSTM fall detection model (#20).

Conv1d layers extract local temporal patterns per PCA-reduced channel,
then a bidirectional LSTM models the sequence over time before a final
linear classifier. Input: (batch, timesteps, channels) — matches the
output shape of model/preprocessing/pipeline.py (e.g. (N, 250, 30)).
"""
import torch
import torch.nn as nn


class CNNLSTM(nn.Module):
    def __init__(
        self,
        in_channels: int,
        num_classes: int,
        cnn_channels: int = 64,
        lstm_hidden: int = 128,
        lstm_layers: int = 1,
        dropout: float = 0.3,
    ):
        super().__init__()
        self.conv1 = nn.Conv1d(in_channels, cnn_channels, kernel_size=5, padding=2)
        self.bn1 = nn.BatchNorm1d(cnn_channels)
        self.pool1 = nn.MaxPool1d(2)
        self.conv2 = nn.Conv1d(cnn_channels, cnn_channels * 2, kernel_size=5, padding=2)
        self.bn2 = nn.BatchNorm1d(cnn_channels * 2)
        self.pool2 = nn.MaxPool1d(2)
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(dropout)
        self.lstm = nn.LSTM(
            input_size=cnn_channels * 2,
            hidden_size=lstm_hidden,
            num_layers=lstm_layers,
            batch_first=True,
            bidirectional=True,
        )
        self.fc = nn.Linear(lstm_hidden * 2, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (batch, timesteps, channels) -> Conv1d wants (batch, channels, timesteps)
        x = x.permute(0, 2, 1)
        x = self.pool1(self.relu(self.bn1(self.conv1(x))))
        x = self.pool2(self.relu(self.bn2(self.conv2(x))))
        x = self.dropout(x)
        # back to (batch, timesteps, features) for the LSTM
        x = x.permute(0, 2, 1)
        lstm_out, _ = self.lstm(x)
        last_step = lstm_out[:, -1, :]
        return self.fc(last_step)
