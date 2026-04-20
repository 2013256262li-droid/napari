import numpy as np
from qtpy.QtCore import Qt
from qtpy.QtWidgets import (
    QWidget,
)
from superqt import QLabeledSlider

from napari._qt.layer_controls.widgets.qt_widget_controls_base import (
    QtWidgetControlsBase,
    QtWrappedLabel,
)
from napari._qt.utils import qt_signals_blocked
from napari.layers import Labels
from napari.layers.labels._labels_constants import (
    BRUSH_SIZE_STEP,
    MAX_BRUSH_SIZE,
    MIN_BRUSH_SIZE,
)
from napari.utils.notifications import show_info
from napari.utils.translations import trans


class QtBrushSizeSliderControl(QtWidgetControlsBase):
    """
    Class that wraps the connection of events/signals between the current brush
    size attribute and Qt widgets.

    Parameters
    ----------
    parent: qtpy.QtWidgets.QWidget
        An instance of QWidget that will be used as widgets parent
    layer : napari.layers.Labels
        An instance of a napari Labels layer.

    Attributes
    ----------
    brush_size_slider : superqt.QLabeledDoubleSlider
        Slider controlling current brush size of the layer.
    brush_size_slider_label : napari._qt.layer_controls.widgets.qt_widget_controls_base.QtWrappedLabel
        Label for the brush size chooser widget.
    """

    def __init__(self, parent: QWidget, layer: Labels) -> None:
        super().__init__(parent, layer)
        self._layer.events.brush_size.connect(self._on_brush_size_change)

        sld = QLabeledSlider(Qt.Orientation.Horizontal)
        sld.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        sld.setMinimum(MIN_BRUSH_SIZE)
        sld.setMaximum(MAX_BRUSH_SIZE)
        sld.setSingleStep(BRUSH_SIZE_STEP)
        sld.valueChanged.connect(self._on_slider_value_changed)
        self.brush_size_slider = sld
        self._on_brush_size_change()

        self.brush_size_slider_label = QtWrappedLabel(trans._('brush size:'))

    def _on_slider_value_changed(self, value: int) -> None:
        """Handle slider value changes with bounds checking."""
        if value < MIN_BRUSH_SIZE:
            show_info(
                trans._(
                    'Brush size is already at minimum ({min_size}).',
                    min_size=MIN_BRUSH_SIZE,
                )
            )
            self._layer.brush_size = MIN_BRUSH_SIZE
        elif value > MAX_BRUSH_SIZE:
            show_info(
                trans._(
                    'Brush size is already at maximum ({max_size}).',
                    max_size=MAX_BRUSH_SIZE,
                )
            )
            self._layer.brush_size = MAX_BRUSH_SIZE
        else:
            self._layer.brush_size = value

    def _on_brush_size_change(self) -> None:
        """Receive layer model brush size change event and update the slider."""
        with qt_signals_blocked(self.brush_size_slider):
            value = self._layer.brush_size
            value = int(np.clip(value, MIN_BRUSH_SIZE, MAX_BRUSH_SIZE))
            self.brush_size_slider.setValue(value)

    def get_widget_controls(self) -> list[tuple[QtWrappedLabel, QWidget]]:
        return [(self.brush_size_slider_label, self.brush_size_slider)]
