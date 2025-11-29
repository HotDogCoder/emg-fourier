import sys
import serial
import numpy as np
import pyqtgraph as pg
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer
from scipy.signal import butter, filtfilt

# Set up the serial connection
serial_port = '/dev/tty.usbserial-110'  # Adjust based on your system
baud_rate = 9600
ser = serial.Serial(serial_port, baud_rate)

class EMGPlotter:
    def __init__(self):
        # Create the PyQtGraph application and plot window
        self.app = QApplication([])
        self.win = pg.GraphicsLayoutWidget(show=True, title="Real-Time EMG Signal")
        self.win.resize(1000, 800)
        self.win.setWindowTitle("EMG Signal Plot")

        # Plot 1: Raw EMG Data
        self.raw_plot = self.win.addPlot(title="Raw EMG Data")
        self.raw_plot.setYRange(0, 5000)  # Adjust for the range of your EMG signal
        self.raw_plot.setLabel('left', 'Signal', units='')  # Units if applicable
        self.raw_plot.setLabel('bottom', 'Samples', units='')
        self.raw_curve = self.raw_plot.plot(pen=pg.mkPen('b', width=2))  # Blue line

        # Plot 2: Filtered Data for Fourier
        self.win.nextRow()  # Move to the next row for the second plot
        self.filtered_plot = self.win.addPlot(title="Filtered Data for Fourier")
        self.filtered_plot.setYRange(0, 5000)  # Same range, can be adjusted
        self.filtered_plot.setLabel('left', 'Signal', units='')
        self.filtered_plot.setLabel('bottom', 'Groups', units='')
        self.filtered_curve = self.filtered_plot.plot(pen=pg.mkPen('r', width=2))  # Red line

        # Plot 3: Fourier Transform
        self.win.nextRow()  # Move to the next row for the third plot
        self.fourier_plot = self.win.addPlot(title="Fourier Transform")
        self.fourier_plot.setLabel('left', 'Amplitude', units='')
        self.fourier_plot.setLabel('bottom', 'Frequency', units='Hz')
        self.fourier_curve = self.fourier_plot.plot(pen=pg.mkPen('g', width=2))  # Green line

        # Data storage
        self.raw_data = []
        self.filtered_data = []
        self.temp_group = []  # Temporary group for 10 samples

        # Timer for real-time updates
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(50)  # Update every 50 ms

    def bandpass_filter(self, data, lowcut=20, highcut=450, fs=1000, order=4):
        """
        Applies a Butterworth bandpass filter to the signal.
        - data: array of signal values
        - lowcut, highcut: frequency limits in Hz
        - fs: sampling frequency (Hz)
        - order: filter steepness
        """
        nyquist = 0.5 * fs
        low = lowcut / nyquist
        high = highcut / nyquist
        b, a = butter(order, [low, high], btype='band')
        y = filtfilt(b, a, data)
        return y

    def update_plot(self):
        global ser
        if ser.in_waiting:
            try:
                line = ser.readline().decode('utf-8').strip()
                value = int(line)
                self.raw_data.append(value)

                if len(self.raw_data) > 500:
                    self.raw_data.pop(0)

                # Show raw EMG
                self.raw_curve.setData(self.raw_data)

                # --- Apply band-pass filter when enough samples ---
                if len(self.raw_data) > 20:
                    # fs=1000 assumed; adjust if different
                    filtered = self.bandpass_filter(np.array(self.raw_data), lowcut=20, highcut=450, fs=1000, order=4)

                    # Keep same size as raw
                    self.filtered_data = filtered[-500:].tolist()

                    # Plot the filtered data (red)
                    self.filtered_curve.setData(self.filtered_data)

                    # Update Fourier transform
                    self.update_fourier_plot(self.filtered_data)

            except ValueError:
                pass

    def update_fourier_plot(self, filtered_data):
        filtered_array = np.array(filtered_data)
        fourier = np.fft.fft(filtered_array)
        frequencies = np.fft.fftfreq(len(filtered_array), d=1/1000.0)  # 1/fs

        positive_freqs = frequencies[:len(frequencies)//2]
        positive_amplitudes = np.abs(fourier[:len(fourier)//2])

        self.fourier_plot.clear()

        # Draw "stem" style lines
        for f, a in zip(positive_freqs, positive_amplitudes):
            line = pg.PlotDataItem([f, f], [0, a], pen=pg.mkPen('g', width=2))
            self.fourier_plot.addItem(line)




    def run(self):
        # Start the application
        self.win.show()
        sys.exit(self.app.exec_())

if __name__ == '__main__':
    plotter = EMGPlotter()
    plotter.run()