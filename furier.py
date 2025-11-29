import numpy as np
import matplotlib.pyplot as plt

# Simulate a 1-second EMG-like signal
fs = 1000  # Hz
t = np.linspace(0, 1, fs, endpoint=False)
emg = 0.5*np.sin(2*np.pi*60*t) + 1.0*np.sin(2*np.pi*120*t) + 0.2*np.random.randn(fs)

# Compute FFT
fourier = np.fft.fft(emg)
frequencies = np.fft.fftfreq(len(emg), d=1/fs)
positive_freqs = frequencies[:len(frequencies)//2]
positive_amplitudes = np.abs(fourier[:len(fourier)//2])

# Display first few values
for f, a in zip(positive_freqs[:10], positive_amplitudes[:10]):
    print(f"{f:7.1f} Hz  |  {a:10.3f}")


