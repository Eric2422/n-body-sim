"""Run with python -m unittest discover -s src -p test_plot.py."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import matplotlib.animation as animation
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image

from plot import Plot


class TestPlot(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)
        plt.switch_backend("Agg")

    def make_plot(self, count=1):
        data = pd.DataFrame(
            [(t, i + t, i, t) for t in (0, 0.5, 1) for i in range(count)],
            columns=["t", "x", "y", "z"]
        )
        plot = Plot(data, time_step_size=0.5)
        self.addCleanup(plt.close, plot.PLOT.figure)
        return plot

    def test_frames_contain_one_time_step(self):
        for count in (1, 2, 4):
            with self.subTest(count=count):
                plot = self.make_plot(count)
                frames = list(plot.PLOT_ANIMATION.new_frame_seq())
                self.assertEqual(frames, [0, 1, 2])
                for frame in frames:
                    plot.update(frame)
                    x, _, _ = plot.PLOT.get_data_3d()
                    self.assertEqual(list(x), [i + frame / 2 for i in range(count)])

    def test_default_gif_timing(self):
        path = self.path / "test.gif"
        self.make_plot().save_to_file(path)
        with Image.open(path) as image:
            self.assertEqual(image.n_frames, 3)
            self.assertEqual(image.info["duration"], 500)

    def test_mp4_writer_and_playback_rate(self):
        plot = self.make_plot()
        with patch.object(animation.writers, "is_available", return_value=True), \
                patch.object(plot.PLOT_ANIMATION, "save") as save:
            plot.save_to_file("test.mp4", fps=24)
            save.assert_called_once_with("test.mp4", writer="ffmpeg", fps=24)

    def test_missing_ffmpeg(self):
        plot = self.make_plot()
        with patch.object(animation.writers, "is_available", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "FFmpeg"):
                plot.save_to_file(self.path / "test.mp4")

    def test_invalid_options(self):
        plot = self.make_plot()
        with self.assertRaises(ValueError):
            plot.save_to_file(self.path / "test.png")
        for fps in (0, -1, float("nan"), float("inf")):
            with self.subTest(fps=fps), self.assertRaises(ValueError):
                plot.save_to_file(self.path / "test.mp4", fps=fps)
