import sys
import serial
import numpy as np
import pyqtgraph as pg
import csv, time, os
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from scipy.signal import butter, filtfilt

# === CONFIG ===
serial_port = '/dev/tty.usbserial-10'  # adjust for your system
baud_rate = 9600
fs = 1000  # sampling frequency (Hz)
window_size = 500  # number of samples per record (~0.5 s)
dataset_file = "emg_dataset.csv"

# === SERIAL ===
ser = serial.Serial(serial_port, baud_rate)

# === ASK USER ===
label = input("Which finger are we training? (thumb/index/middle/ring/pinky/rest): ").strip().lower()
if not label:
    label = "unknown"

print(f"Recording data for finger: {label}")
print("Close the plot window to stop recording.\n")

# === CREATE DATASET FILE IF NOT EXISTS ===
file_exists = os.path.isfile(dataset_file)
with open(dataset_file, 'a', newline='') as f:
    writer = csv.writer(f)
    if not file_exists:
        writer.writerow(["timestamp", "label", "rms", "mean_freq", "median_freq",
                         "raw_data", "filtered_data"])

class EMGPlotter:
    def __init__(self):
        self.app = QApplication([])
        self.win = pg.GraphicsLayoutWidget(show=True, title="Real-Time EMG Signal")
        self.win.resize(1000, 800)
        self.win.setWindowTitle("EMG Signal Plot")

        # --- Raw Plot ---
        self.raw_plot = self.win.addPlot(title="Raw EMG Data")
        self.raw_plot.setYRange(0, 5000)
        self.raw_curve = self.raw_plot.plot(pen=pg.mkPen('b', width=2))

        # --- Filtered Plot ---
        self.win.nextRow()
        self.filtered_plot = self.win.addPlot(title="Filtered EMG Data")
        self.filtered_plot.setYRange(0, 5000)
        self.filtered_curve = self.filtered_plot.plot(pen=pg.mkPen('r', width=2))

        # --- Fourier Plot ---
        self.win.nextRow()
        self.fourier_plot = self.win.addPlot(title="Fourier Transform")
        self.fourier_plot.setLabel('bottom', 'Frequency', units='Hz')
        self.fourier_curve = self.fourier_plot.plot(pen=pg.mkPen('g', width=2))

        self.raw_data = []

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(50)  # update every 50 ms

    # --- Bandpass filter ---
    def bandpass_filter(self, data, lowcut=20, highcut=450, fs=1000, order=4):
        nyq = 0.5 * fs
        low, high = lowcut / nyq, highcut / nyq
        b, a = butter(order, [low, high], btype='band')
        return filtfilt(b, a, data)

    # --- Fourier update ---
    def update_fourier_plot(self, filtered_data):
        filtered_array = np.array(filtered_data)
        fourier = np.fft.fft(filtered_array)
        freqs = np.fft.fftfreq(len(filtered_array), d=1/fs)

        pos_mask = freqs >= 0
        freqs = freqs[pos_mask]
        amps = np.abs(fourier[pos_mask])

        self.fourier_curve.setData(freqs, amps)
        return freqs, amps

    # --- Feature extraction ---
    def compute_features(self, data, freqs, amps):
        rms = np.sqrt(np.mean(np.square(data)))
        mean_freq = np.sum(freqs * amps) / np.sum(amps)
        cumulative = np.cumsum(amps)
        median_freq = freqs[np.where(cumulative >= cumulative[-1] / 2)[0][0]]
        return rms, mean_freq, median_freq

    # --- Save one record ---
    def save_record(self, raw_data, filtered_data, rms, mean_freq, median_freq):
        with open(dataset_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                time.time(), label, rms, mean_freq, median_freq,
                raw_data.tolist(), filtered_data.tolist()
            ])

    # --- Main update loop ---
    def update_plot(self):
        global ser
        if ser.in_waiting:
            try:
                line = ser.readline().decode('utf-8').strip()
                value = int(line)
                self.raw_data.append(value)

                # keep only the last 500 samples
                if len(self.raw_data) > window_size:
                    self.raw_data = self.raw_data[-window_size:]

                self.raw_curve.setData(self.raw_data)

                # process when enough data
                if len(self.raw_data) == window_size:
                    filtered = self.bandpass_filter(np.array(self.raw_data))
                    self.filtered_curve.setData(filtered)

                    freqs, amps = self.update_fourier_plot(filtered)
                    rms, mean_f, median_f = self.compute_features(filtered, freqs, amps)

                    # save record to CSV
                    self.save_record(self.raw_data, filtered, rms, mean_f, median_f)

            except ValueError:
                pass

    def run(self):
        self.win.show()
        sys.exit(self.app.exec_())

# === RUN ===
if __name__ == '__main__':
    plotter = EMGPlotter()
    plotter.run()
