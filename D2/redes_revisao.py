"""LSTM and TCN from the D2 notebook, evaluated on the common historical window."""
import numpy as np
import torch
from sklearn.preprocessing import MinMaxScaler
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

HISTORY = 30

class LSTMForecaster(nn.Module):
    def __init__(self, input_dim, hidden_dim=64, num_layers=2, dropout=0.2):
        super().__init__()
        self.lstm = nn.LSTM(input_dim, hidden_dim, num_layers, batch_first=True, dropout=dropout)
        self.fc = nn.Linear(hidden_dim, 1)
    def forward(self, x):
        out, _ = self.lstm(x)
        return self.fc(out[:, -1, :])

# 4.2 Definição da TCN (Temporal Convolutional Network com convoluções causais dilatadas)
class CausalConv1d(nn.Module):
    def __init__(self, in_ch, out_ch, kernel_size, dilation):
        super().__init__()
        self.pad = (kernel_size - 1) * dilation
        self.conv = nn.Conv1d(in_ch, out_ch, kernel_size, padding=self.pad, dilation=dilation)
    def forward(self, x):
        out = self.conv(x)
        return out[:, :, :-self.pad]

class TCNForecaster(nn.Module):
    def __init__(self, input_dim, channels=32, kernel_size=3):
        super().__init__()
        self.net = nn.Sequential(
            CausalConv1d(input_dim, channels, kernel_size, dilation=1),
            nn.ReLU(),
            CausalConv1d(channels, channels, kernel_size, dilation=2),
            nn.ReLU(),
            CausalConv1d(channels, channels, kernel_size, dilation=4),
            nn.ReLU()
        )
        self.fc = nn.Linear(channels, 1)
    def forward(self, x):
        # x: (batch, seq_len, features) -> (batch, features, seq_len)
        x = x.transpose(1, 2)
        out = self.net(x)
        return self.fc(out[:, :, -1])

def treinar_redes(inputs, cut, *, observado=None, epochs=80, batch_size=32, threads=2):
    """Fit the scaler and both architectures before the origin of the test window."""
    torch.set_num_threads(threads)
    scaler = MinMaxScaler().fit(inputs[:cut])
    scaled = scaler.transform(inputs).astype(np.float32)
    seq = np.stack([scaled[i-HISTORY:i] for i in range(HISTORY, cut)])
    labels = scaled[HISTORY:cut, :1]
    if observado is not None:
        keep = observado[HISTORY:cut]
        seq, labels = seq[keep], labels[keep]
    models = {}
    for name, architecture in (("lstm_operacao_fixa", LSTMForecaster), ("tcn_operacao_fixa", TCNForecaster)):
        torch.manual_seed(42)
        model = architecture(inputs.shape[1])
        optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
        loss = nn.MSELoss()
        batches = DataLoader(TensorDataset(torch.from_numpy(seq), torch.from_numpy(labels)), batch_size=batch_size, shuffle=True)
        for _ in range(epochs):
            for x, y in batches:
                optimizer.zero_grad()
                loss(model(x), y).backward()
                optimizer.step()
        models[name] = model.eval()
    return models, scaler, scaled


def prever_redes(models, scaler, scaled, starts, horizon):
    indices = starts[:, None] + np.arange(-HISTORY, 0)
    for name, model in models.items():
        context = scaled[indices].copy()
        results = []
        for _ in range(horizon):
            with torch.no_grad():
                scaled_oil = model(torch.from_numpy(context)).numpy().ravel()
            oil = np.maximum(0.0, (scaled_oil - scaler.min_[0]) / scaler.scale_[0])
            results.append(oil)
            new = context[:, -1].copy()
            new[:, 0] = oil * scaler.scale_[0] + scaler.min_[0]
            context = np.concatenate([context[:, 1:], new[:, None, :]], axis=1)
        yield name, np.stack(results, axis=1)
