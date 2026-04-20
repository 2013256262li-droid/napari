import numpy as np
import pytest
from qtpy.QtCore import Qt

from napari._qt.layer_controls.qt_labels_controls import QtLabelsControls
from napari.layers import Labels
from napari.layers.labels._labels_constants import (
    MAX_BRUSH_SIZE,
    MIN_BRUSH_SIZE,
    IsoCategoricalGradientMode,
    LabelsRendering,
)
from napari.utils.colormaps import DirectLabelColormap, colormap_utils

np.random.seed(0)
_LABELS = np.random.randint(5, size=(10, 15), dtype=np.uint8)
_COLOR = DirectLabelColormap(
    color_dict={
        1: 'white',
        2: 'blue',
        3: 'green',
        4: 'red',
        5: 'yellow',
        None: 'black',
    }
)


@pytest.fixture
def make_labels_controls(qtbot, colormap=None):
    def _make_labels_controls(colormap=colormap):
        layer = Labels(_LABELS, colormap=colormap)
        qtctrl = QtLabelsControls(layer)
        qtbot.add_widget(qtctrl)
        return layer, qtctrl

    return _make_labels_controls


def test_changing_layer_color_mode_updates_combo_box(make_labels_controls):
    """Updating layer color mode changes the combo box selection"""
    layer, qtctrl = make_labels_controls(colormap=_COLOR)

    assert (
        qtctrl._colormode_combobox_control.color_mode_combobox.currentText()
        == 'direct'
    )

    layer.colormap = layer._random_colormap
    assert (
        qtctrl._colormode_combobox_control.color_mode_combobox.currentText()
        == 'auto'
    )


def test_changing_layer_show_selected_label_updates_check_box(
    make_labels_controls,
):
    """See https://github.com/napari/napari/issues/5371"""
    layer, qtctrl = make_labels_controls()
    assert not qtctrl._display_selected_label_checkbox_control.selected_color_checkbox.isChecked()
    assert not layer.show_selected_label

    layer.show_selected_label = True

    assert qtctrl._display_selected_label_checkbox_control.selected_color_checkbox.isChecked()


def test_rendering_combobox(make_labels_controls):
    """Changing the model attribute should update the view"""
    layer, qtctrl = make_labels_controls()
    combo = qtctrl._render_control.render_combobox
    opts = {combo.itemText(i) for i in range(combo.count())}
    rendering_options = {'translucent', 'iso_categorical'}
    assert opts == rendering_options
    # programmatically updating rendering mode updates the combobox
    new_mode = 'iso_categorical'
    layer.rendering = new_mode
    assert combo.findText(new_mode) == combo.currentIndex()


def test_changing_colormap_updates_colorbox(make_labels_controls):
    """Test that changing the colormap on a layer will update color swatch in the combo box"""
    layer, qtctrl = make_labels_controls(colormap=_COLOR)
    color_box = qtctrl._label_control.colorbox

    layer.selected_label = 1

    # For a paint event, which does not occur in a headless qtbot
    color_box.paintEvent(None)

    np.testing.assert_equal(
        color_box.color,
        np.round(np.asarray(layer._selected_color) * 255),
    )

    layer.colormap = colormap_utils.label_colormap(num_colors=5)

    # For a paint event, which does not occur in a headless qtbot
    color_box.paintEvent(None)

    np.testing.assert_equal(
        color_box.color,
        np.round(np.asarray(layer._selected_color) * 255),
    )


def test_selected_color_checkbox(make_labels_controls):
    """Tests that the 'selected color' checkbox sets the 'show_selected_label' property properly."""
    layer, qtctrl = make_labels_controls()
    qtctrl._display_selected_label_checkbox_control.selected_color_checkbox.setChecked(
        True
    )
    assert layer.show_selected_label
    qtctrl._display_selected_label_checkbox_control.selected_color_checkbox.setChecked(
        False
    )
    assert not layer.show_selected_label
    qtctrl._display_selected_label_checkbox_control.selected_color_checkbox.setChecked(
        True
    )
    assert layer.show_selected_label


def test_contiguous_labels_checkbox(make_labels_controls):
    """Tests that the 'contiguous' checkbox sets the 'contiguous' property properly."""
    layer, qtctrl = make_labels_controls()
    qtctrl._contiguous_checkbox_control.contiguous_checkbox.setChecked(True)
    assert layer.contiguous
    qtctrl._contiguous_checkbox_control.contiguous_checkbox.setChecked(False)
    assert not layer.contiguous
    qtctrl._contiguous_checkbox_control.contiguous_checkbox.setChecked(True)
    assert layer.contiguous


def test_preserve_labels_checkbox(make_labels_controls):
    """Tests that the 'preserve labels' checkbox sets the 'preserve_labels' property properly."""
    layer, qtctrl = make_labels_controls()
    qtctrl._preserve_labels_checkbox_control.preserve_labels_checkbox.setChecked(
        True
    )
    assert layer.preserve_labels
    qtctrl._preserve_labels_checkbox_control.preserve_labels_checkbox.setChecked(
        False
    )
    assert not layer.preserve_labels
    qtctrl._preserve_labels_checkbox_control.preserve_labels_checkbox.setChecked(
        True
    )
    assert layer.preserve_labels


def test_change_label_selector_range(make_labels_controls):
    """Changing the label layer dtype should update label selector range."""
    layer, qtctrl = make_labels_controls()
    assert layer.data.dtype == np.uint8
    assert qtctrl._label_control.selection_spinbox.minimum() == 0
    assert qtctrl._label_control.selection_spinbox.maximum() == 255

    layer.data = layer.data.astype(np.int8)

    assert qtctrl._label_control.selection_spinbox.minimum() == -128
    assert qtctrl._label_control.selection_spinbox.maximum() == 127


def test_initial_label_selector_value(make_labels_controls):
    """Initializing the label selector spinbox to an initial value."""
    layer, qtctrl = make_labels_controls()
    assert (
        qtctrl._label_control.selection_spinbox.value() == layer.selected_label
    )


def test_change_iso_gradient_mode(make_labels_controls):
    """Changing the iso gradient mode should update the layer and vice versa."""
    layer, qtctrl = make_labels_controls()
    qtctrl.ndisplay = 3
    assert layer.rendering == LabelsRendering.ISO_CATEGORICAL
    assert layer.iso_gradient_mode == IsoCategoricalGradientMode.FAST

    # Change the iso gradient mode via the control, check the layer
    qtctrl._render_control.iso_gradient_combobox.setCurrentEnum(
        IsoCategoricalGradientMode.SMOOTH
    )
    assert layer.iso_gradient_mode == IsoCategoricalGradientMode.SMOOTH

    # Change the iso gradient mode via the layer, check the control
    layer.iso_gradient_mode = IsoCategoricalGradientMode.FAST
    assert (
        qtctrl._render_control.iso_gradient_combobox.currentEnum()
        == IsoCategoricalGradientMode.FAST
    )


def test_iso_gradient_mode_hidden_for_2d(make_labels_controls):
    """Test that the iso gradient mode control is hidden with 2D view."""
    layer, qtctrl = make_labels_controls()
    assert qtctrl._render_control.iso_gradient_combobox.isHidden()
    layer.data = np.random.randint(5, size=(10, 15), dtype=np.uint8)
    assert qtctrl._render_control.iso_gradient_combobox.isHidden()
    qtctrl.ndisplay = 3
    assert not qtctrl._render_control.iso_gradient_combobox.isHidden()
    qtctrl.ndisplay = 2
    assert qtctrl._render_control.iso_gradient_combobox.isHidden()


def test_iso_gradient_mode_with_rendering(make_labels_controls):
    """Test the iso gradeint mode control is enabled for iso_categorical rendering."""
    layer, qtctrl = make_labels_controls()
    qtctrl.ndisplay = 3
    assert layer.rendering == LabelsRendering.ISO_CATEGORICAL
    assert (
        qtctrl._render_control.iso_gradient_combobox.currentText()
        == IsoCategoricalGradientMode.FAST
    )
    assert qtctrl._render_control.iso_gradient_combobox.isEnabled()
    layer.rendering = LabelsRendering.TRANSLUCENT
    assert not qtctrl._render_control.iso_gradient_combobox.isEnabled()
    layer.rendering = LabelsRendering.ISO_CATEGORICAL
    assert qtctrl._render_control.iso_gradient_combobox.isEnabled()


def test_new_label_button_updates_color_preview(make_labels_controls, qtbot):
    """Test that clicking new label button updates the color preview."""
    layer, qtctrl = make_labels_controls(colormap=_COLOR)
    color_box = qtctrl._label_control.colorbox

    layer.selected_label = 1
    color_box.paintEvent(None)
    initial_color = color_box.color
    assert initial_color is not None
    assert layer._selected_color is not None
    np.testing.assert_equal(
        initial_color,
        np.round(np.asarray(layer._selected_color) * 255),
    )

    qtbot.mouseClick(qtctrl._label_control.new_label_button, Qt.MouseButton.LeftButton)

    assert layer.selected_label == 5
    color_box.paintEvent(None)
    new_color = color_box.color
    assert new_color is not None
    assert new_color != initial_color
    np.testing.assert_equal(
        new_color,
        np.round(np.asarray(layer._selected_color) * 255),
    )


def test_go_to_background_button_updates_color_preview(make_labels_controls, qtbot):
    """Test that clicking go to background button updates the color preview to checkerboard."""
    layer, qtctrl = make_labels_controls(colormap=_COLOR)
    color_box = qtctrl._label_control.colorbox

    layer.selected_label = 2
    color_box.paintEvent(None)
    assert color_box.color is not None
    assert layer._selected_color is not None

    qtbot.mouseClick(qtctrl._label_control.go_to_background_button, Qt.MouseButton.LeftButton)

    assert layer.selected_label == layer.colormap.background_value
    assert layer._selected_color is None
    color_box.paintEvent(None)
    assert color_box.color is None


def test_label_selector_spinbox_syncs_with_color_preview(make_labels_controls):
    """Test that changing label via spinbox syncs with color preview."""
    layer, qtctrl = make_labels_controls(colormap=_COLOR)
    color_box = qtctrl._label_control.colorbox
    spinbox = qtctrl._label_control.selection_spinbox

    layer.selected_label = 3
    color_box.paintEvent(None)
    color_3 = color_box.color
    assert color_3 is not None
    np.testing.assert_equal(
        color_3,
        np.round(np.asarray(layer._selected_color) * 255),
    )

    spinbox.setValue(1)
    assert layer.selected_label == 1
    color_box.paintEvent(None)
    color_1 = color_box.color
    assert color_1 is not None
    assert color_1 != color_3
    np.testing.assert_equal(
        color_1,
        np.round(np.asarray(layer._selected_color) * 255),
    )

    spinbox.setValue(0)
    assert layer.selected_label == layer.colormap.background_value
    assert layer._selected_color is None
    color_box.paintEvent(None)
    assert color_box.color is None


def test_brush_size_slider_bounds(make_labels_controls):
    """Test that brush size slider respects the unified bounds."""
    layer, qtctrl = make_labels_controls()
    slider = qtctrl._brush_size_slider_control.brush_size_slider

    assert slider.minimum() == MIN_BRUSH_SIZE
    assert slider.maximum() == MAX_BRUSH_SIZE
    assert slider.singleStep() == 1

    slider.setValue(50)
    assert layer.brush_size == 50

    slider.setValue(MIN_BRUSH_SIZE)
    assert layer.brush_size == MIN_BRUSH_SIZE

    slider.setValue(MAX_BRUSH_SIZE)
    assert layer.brush_size == MAX_BRUSH_SIZE

    layer.brush_size = 0
    assert layer.brush_size == MIN_BRUSH_SIZE
    assert slider.value() == MIN_BRUSH_SIZE

    layer.brush_size = MAX_BRUSH_SIZE + 100
    assert layer.brush_size == MAX_BRUSH_SIZE
    assert slider.value() == MAX_BRUSH_SIZE


def test_brush_size_setter_idempotent_via_ui(make_labels_controls):
    """Test that setting same brush size via UI does not trigger redundant events."""
    layer, qtctrl = make_labels_controls()
    slider = qtctrl._brush_size_slider_control.brush_size_slider

    event_count = [0]
    def count_event():
        event_count[0] += 1
    layer.events.brush_size.connect(count_event)

    slider.setValue(30)
    assert event_count[0] == 1
    assert layer.brush_size == 30

    slider.setValue(30)
    assert event_count[0] == 1

    slider.setValue(MIN_BRUSH_SIZE)
    assert event_count[0] == 2
    assert layer.brush_size == MIN_BRUSH_SIZE

    layer.brush_size = MIN_BRUSH_SIZE - 10
    assert event_count[0] == 2
    assert layer.brush_size == MIN_BRUSH_SIZE

    slider.setValue(MAX_BRUSH_SIZE)
    assert event_count[0] == 3
    assert layer.brush_size == MAX_BRUSH_SIZE

    layer.brush_size = MAX_BRUSH_SIZE + 10
    assert event_count[0] == 3
    assert layer.brush_size == MAX_BRUSH_SIZE


def test_all_label_modification_paths_sync_color_preview(make_labels_controls, qtbot):
    """Test that all label modification paths sync with color preview."""
    layer, qtctrl = make_labels_controls(colormap=_COLOR)
    color_box = qtctrl._label_control.colorbox
    spinbox = qtctrl._label_control.selection_spinbox

    captured_states = []
    def on_selected_label_change():
        color_box.paintEvent(None)
        captured_states.append({
            'selected_label': layer.selected_label,
            'selected_color': layer._selected_color,
            'colorbox_color': color_box.color,
        })
    layer.events.selected_label.connect(on_selected_label_change)

    layer.selected_label = 1
    assert len(captured_states) == 1
    assert captured_states[-1]['selected_label'] == 1
    assert captured_states[-1]['selected_color'] is not None
    assert captured_states[-1]['colorbox_color'] is not None
    np.testing.assert_equal(
        captured_states[-1]['colorbox_color'],
        np.round(np.asarray(captured_states[-1]['selected_color']) * 255),
    )

    spinbox.setValue(2)
    assert len(captured_states) == 2
    assert captured_states[-1]['selected_label'] == 2
    assert captured_states[-1]['selected_color'] is not None
    assert captured_states[-1]['colorbox_color'] is not None

    qtbot.mouseClick(qtctrl._label_control.go_to_background_button, Qt.MouseButton.LeftButton)
    assert len(captured_states) == 3
    assert captured_states[-1]['selected_label'] == layer.colormap.background_value
    assert captured_states[-1]['selected_color'] is None
    assert captured_states[-1]['colorbox_color'] is None

    qtbot.mouseClick(qtctrl._label_control.new_label_button, Qt.MouseButton.LeftButton)
    assert len(captured_states) == 4
    assert captured_states[-1]['selected_label'] == 5
    assert captured_states[-1]['selected_color'] is not None
    assert captured_states[-1]['colorbox_color'] is not None


def test_foreground_background_swap_via_layer(make_labels_controls):
    """Test that foreground/background swap via layer API syncs with UI."""
    layer, qtctrl = make_labels_controls(colormap=_COLOR)
    color_box = qtctrl._label_control.colorbox
    spinbox = qtctrl._label_control.selection_spinbox

    from napari.layers.labels._labels_key_bindings import swap_selected_and_background_labels

    layer.selected_label = 3
    color_box.paintEvent(None)
    assert color_box.color is not None
    assert layer._selected_color is not None
    assert spinbox.value() == 3

    swap_selected_and_background_labels(layer)

    assert layer.selected_label == layer.colormap.background_value
    assert layer._selected_color is None
    assert layer._prev_selected_label == 3
    color_box.paintEvent(None)
    assert color_box.color is None
    assert spinbox.value() == layer.colormap.background_value

    swap_selected_and_background_labels(layer)

    assert layer.selected_label == 3
    assert layer._selected_color is not None
    assert layer._prev_selected_label is None
    color_box.paintEvent(None)
    assert color_box.color is not None
    assert spinbox.value() == 3
