"""PCA9685 pan-tilt servo control for Raspberry Pi."""
from adafruit_pca9685 import PCA9685

class PanTiltController:
    def __init__(self, i2c, pan_channel=0, tilt_channel=1, frequency=50,
                 min_pulse_us=1000, max_pulse_us=2000, center_pulse_us=1500):
        self.pca = PCA9685(i2c)
        self.pca.frequency = frequency
        self.pan_channel, self.tilt_channel = pan_channel, tilt_channel
        self.min_pulse_us, self.max_pulse_us = min_pulse_us, max_pulse_us
        self.center_pulse_us = center_pulse_us
        self.pan_pulse_us = self.tilt_pulse_us = center_pulse_us
        self.set_pan(center_pulse_us)
        self.set_tilt(center_pulse_us)

    def _write(self, channel, pulse_us):
        pulse_us = max(self.min_pulse_us, min(self.max_pulse_us, int(pulse_us)))
        self.pca.channels[channel].duty_cycle = int(pulse_us * 65535 / 20000)
        return pulse_us

    def set_pan(self, pulse_us):
        self.pan_pulse_us = self._write(self.pan_channel, pulse_us)

    def set_tilt(self, pulse_us):
        self.tilt_pulse_us = self._write(self.tilt_channel, pulse_us)

    def move_by(self, pan_step=0, tilt_step=0):
        self.set_pan(self.pan_pulse_us + int(pan_step))
        self.set_tilt(self.tilt_pulse_us + int(tilt_step))

    def center(self):
        self.set_pan(self.center_pulse_us)
        self.set_tilt(self.center_pulse_us)

    def get_pulses(self):
        return self.pan_pulse_us, self.tilt_pulse_us

    def get_estimated_angles(self):
        span = self.max_pulse_us - self.min_pulse_us
        return ((self.pan_pulse_us-self.min_pulse_us)*180/span,
                (self.tilt_pulse_us-self.min_pulse_us)*180/span)

    def deinit(self):
        self.pca.channels[self.pan_channel].duty_cycle = 0
        self.pca.channels[self.tilt_channel].duty_cycle = 0
        self.pca.deinit()
