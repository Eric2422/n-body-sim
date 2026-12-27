"""Module for plotting the results of simulations. See :class:`Plot`
for more details.
"""

import math
from pathlib import Path
import typing

import matplotlib.animation as animation
import matplotlib.pyplot as plt
import matplotlib.lines
import numpy as np
import pandas as pd


class Plot:
    """A Matplotlib plot of the movement of particles over time. The plot will
    be run in real-time (i.e., each second of the simulation will be displayed
    as a second of animation).

    Parameters
    ----------
    `data_frame` : :class:`pandas.DataFrame`
        A data frame with four columns: t, x, y, and z.
        Contains the time and position of particles.
    `time_step_size` : `float`, default=1.0
        The amount of time between each frame.
    `margin` : `float`, default=1.25
        The amount of extra space in each dimension as a factor of its size.

        For example, if the x dimension has a range of [-1.0, 1.0], a margin of
        1.25 means that the plot will have an x range of [-1.25, 1.25].
    `min` : `float`, default=1.0
        The minimum size of each dimension.

    Attributes
    ----------
    `DATA_FRAME` : :class:`pandas.DataFrame`
        The data frame that the plot will read and display as an animation.
    `PLOT` : :class:`matplotlib.lines.Line2D`
        The plot created internally.
    `FPS` : `float`
        The number of frames per second that the animation runs at.
    `PLOT_ANIMATION` : :class:`matplotlib.lines.Line2D`
        The animation of :attr:`PLOT`.
    """

    @typing.override
    def __init__(
        self,
        data_frame: pd.DataFrame,
        time_step_size: float = 1.0,
        margin: float = 1.25,
        min: float = 1.0
    ) -> None:
        fig = plt.figure()
        ax = fig.add_subplot(111, projection='3d')

        self.DATA_FRAME = data_frame

        # Plot initial data points, one for each particle.
        initial_data = data_frame[data_frame['t'] == 0]
        self.PLOT, = ax.plot(
            initial_data.x,
            initial_data.y,
            initial_data.z,
            linestyle="",
            marker="o"
        )

        # Scalar margin
        margin = 1.25

        # Set x limits.
        min_x = np.min(np.array(data_frame['x'].values))
        max_x = np.max(np.array(data_frame['x'].values))
        # Prevent issues from 0 width graphs.
        plot_width = max((max_x - min_x) * margin, min)
        ax.set_xlim(
            min_x - plot_width,
            max_x + plot_width
        )
        ax.set_xlabel('x (m)')

        # Set y limits.
        min_y = np.min(np.array(data_frame['y'].values))
        max_y = np.max(np.array(data_frame['y'].values))
        # Prevent issues from 0 width graphs.
        plot_length = max((max_y - min_y) * margin, min)
        ax.set_ylim(
            min_y - plot_length,
            max_y + plot_length
        )
        ax.set_ylabel('y (m)')

        # Set z limits.
        min_z = np.min(np.array(data_frame['z'].values))
        max_z = np.max(np.array(data_frame['z'].values))
        # Prevent issues from 0 width graphs.
        plot_height = max((max_z - min_z) * margin, min)
        ax.set_zlim(  # type: ignore
            min_z - plot_height,
            max_z + plot_height
        )
        ax.set_zlabel('z (m)')  # type: ignore

        self.FPS = 1 / time_step_size
        self._particle_count = len(initial_data)

        # The animation runs at real speed.
        self.PLOT_ANIMATION = animation.FuncAnimation(
            fig,
            self.update,
            frames=len(data_frame) // self._particle_count,
            interval=time_step_size * 1000,
            blit=True,
            cache_frame_data=False
        )

    def update(self, num: int) -> tuple[matplotlib.lines.Line2D]:
        """Update the plot points of the scatter. Passed into the ``func``
        parameter of:class:`animation.FuncAnimation`. See there for more
        details.

        Parameters
        ----------
        `num` : `int`
            The number of intervals that have elapsed.

        Returns
        -------
        tuple[:class:`matplotlib.lines.Line2D`]
            A tuple containing the artists used to update the plot.
        """
        # The simulation appends one row per particle at each time step.
        start = num * self._particle_count
        data = self.DATA_FRAME.iloc[start:start + self._particle_count]

        self.PLOT.set_data(data.x, data.y)
        self.PLOT.set_3d_properties(data.z)  # type: ignore

        return self.PLOT,

    def show(self) -> None:
        """Display this plot and run the animation."""
        plt.show()

    def save_to_file(
        self, file: str | Path, *, fps: float | None = None
    ) -> None:
        """Save one frame per simulation state as a GIF or MP4.

        The file extension selects the writer. MP4 requires FFmpeg.
        By default, playback follows the simulation time step. Set
        ``fps`` to change playback speed without skipping any frames.
        """
        suffix = Path(file).suffix.lower()
        if fps is None:
            fps = self.FPS
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("FPS must be a finite positive number.")

        if suffix == ".gif":
            writer = "pillow"
        elif suffix == ".mp4":
            if not animation.writers.is_available("ffmpeg"):
                raise RuntimeError(
                    "MP4 export requires FFmpeg. Install it on PATH "
                    "or use GIF output instead."
                )
            writer = "ffmpeg"
        else:
            raise ValueError("Expected a .gif or .mp4 file.")

        self.PLOT_ANIMATION.save(file, writer=writer, fps=fps)
