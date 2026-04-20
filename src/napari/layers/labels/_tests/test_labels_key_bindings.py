from unittest.mock import Mock

import numpy as np
import pytest

from napari.layers import Labels
from napari.layers.labels import _labels_key_bindings
from napari.layers.labels._labels_constants import (
    BRUSH_SIZE_STEP,
    MAX_BRUSH_SIZE,
    MIN_BRUSH_SIZE,
)
from napari.layers.labels._labels_key_bindings import (
    decrease_brush_size,
    decrease_label_id,
    go_to_background_label,
    increase_brush_size,
    increase_label_id,
    new_label,
    swap_selected_and_background_labels,
)


@pytest.fixture
def labels_data_4d():
    labels = np.zeros((5, 7, 8, 9), dtype=int)
    labels[1, 2:4, 4:6, 4:6] = 1
    labels[1, 3:5, 5:7, 6:8] = 2
    labels[2, 3:5, 5:7, 6:8] = 3
    return labels


def test_max_label(labels_data_4d):
    labels = Labels(labels_data_4d)
    new_label(labels)
    assert labels.selected_label == 4


def test_swap_background_label(labels_data_4d):
    labels = Labels(labels_data_4d)
    labels.selected_label = 10
    swap_selected_and_background_labels(labels)
    assert labels.selected_label == labels.colormap.background_value
    swap_selected_and_background_labels(labels)
    assert labels.selected_label == 10


def test_guard_for_out_of_range_selected_label(monkeypatch):
    show_warning_mock = Mock()
    monkeypatch.setattr(
        _labels_key_bindings, 'show_warning', show_warning_mock
    )
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    labels.selected_label = 0
    decrease_label_id(labels)
    assert labels.selected_label == 0
    show_warning_mock.assert_called_once()
    show_warning_mock.call_args_list[0][0][0].startswith('The value -1')
    show_warning_mock.reset_mock()

    labels.selected_label = 255
    increase_label_id(labels)
    assert labels.selected_label == 255
    show_warning_mock.assert_called_once()
    show_warning_mock.call_args_list[0][0][0].startswith('The value 256')


def test_label_overflow(monkeypatch):
    show_warning_mock = Mock()
    monkeypatch.setattr(
        _labels_key_bindings, 'show_warning', show_warning_mock
    )
    data = np.zeros((10, 10), dtype=np.uint8)
    labels = Labels(data)
    new_label(labels)
    assert labels.selected_label == 1
    show_warning_mock.assert_not_called()

    data[0, 0] = 255
    new_label(labels)
    assert labels.selected_label == 1
    show_warning_mock.assert_called_once()
    show_warning_mock.call_args_list[0][0][0].startswith('The value 256')


def test_go_to_background_label(labels_data_4d):
    labels = Labels(labels_data_4d)
    labels.selected_label = 5
    go_to_background_label(labels)
    assert labels.selected_label == labels.colormap.background_value


def test_go_to_background_label_already_there(monkeypatch):
    show_info_mock = Mock()
    monkeypatch.setattr(
        _labels_key_bindings, 'show_info', show_info_mock
    )
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))
    labels.selected_label = labels.colormap.background_value
    go_to_background_label(labels)
    assert labels.selected_label == labels.colormap.background_value
    show_info_mock.assert_called_once()


def test_brush_size_bounds(monkeypatch):
    show_info_mock = Mock()
    monkeypatch.setattr(
        _labels_key_bindings, 'show_info', show_info_mock
    )
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    labels.brush_size = 10
    decrease_brush_size(labels)
    assert labels.brush_size == 10 - BRUSH_SIZE_STEP
    show_info_mock.assert_not_called()

    labels.brush_size = MIN_BRUSH_SIZE
    decrease_brush_size(labels)
    assert labels.brush_size == MIN_BRUSH_SIZE
    show_info_mock.assert_called_once()
    show_info_mock.reset_mock()

    labels.brush_size = MAX_BRUSH_SIZE - 1
    increase_brush_size(labels)
    assert labels.brush_size == MAX_BRUSH_SIZE
    show_info_mock.assert_not_called()

    labels.brush_size = MAX_BRUSH_SIZE
    increase_brush_size(labels)
    assert labels.brush_size == MAX_BRUSH_SIZE
    show_info_mock.assert_called_once()


def test_selected_label_color_sync(labels_data_4d):
    labels = Labels(labels_data_4d)

    labels.selected_label = 1
    color_1 = labels._selected_color
    assert color_1 is not None

    labels.selected_label = labels.colormap.background_value
    assert labels._selected_color is None
    assert labels._prev_selected_label == 1

    swap_selected_and_background_labels(labels)
    assert labels.selected_label == 1
    assert labels._selected_color == color_1
    assert labels._prev_selected_label is None

    go_to_background_label(labels)
    assert labels.selected_label == labels.colormap.background_value
    assert labels._selected_color is None
    assert labels._prev_selected_label == 1


def test_new_label_color_sync(labels_data_4d):
    labels = Labels(labels_data_4d)

    labels.selected_label = 1
    color_1 = labels._selected_color
    assert color_1 is not None

    new_label(labels)
    assert labels.selected_label == 4
    assert labels._selected_color is not None
    assert labels._selected_color != color_1

    go_to_background_label(labels)
    assert labels._selected_color is None
    assert labels._prev_selected_label == 4


def test_decrease_increase_label_id_color_sync(labels_data_4d):
    labels = Labels(labels_data_4d)

    labels.selected_label = 2
    color_2 = labels._selected_color
    assert color_2 is not None

    decrease_label_id(labels)
    assert labels.selected_label == 1
    assert labels._selected_color is not None
    assert labels._selected_color != color_2

    increase_label_id(labels)
    assert labels.selected_label == 2
    assert labels._selected_color == color_2


def test_brush_size_constants():
    assert MIN_BRUSH_SIZE == 1
    assert MAX_BRUSH_SIZE == 100
    assert BRUSH_SIZE_STEP == 1


def test_brush_size_setter_bounds():
    """Test that brush_size setter enforces bounds for all paths."""
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    labels.brush_size = 50
    assert labels.brush_size == 50

    labels.brush_size = 0
    assert labels.brush_size == MIN_BRUSH_SIZE

    labels.brush_size = -100
    assert labels.brush_size == MIN_BRUSH_SIZE

    labels.brush_size = MAX_BRUSH_SIZE + 1
    assert labels.brush_size == MAX_BRUSH_SIZE

    labels.brush_size = 9999
    assert labels.brush_size == MAX_BRUSH_SIZE


def test_brush_size_setter_no_op_when_same():
    """Test that brush_size setter does nothing when value is same after clamping."""
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    event_count = [0]

    def count_event():
        event_count[0] += 1

    labels.events.brush_size.connect(count_event)

    labels.brush_size = 50
    assert event_count[0] == 1

    labels.brush_size = 50
    assert event_count[0] == 1

    labels.brush_size = 0
    assert labels.brush_size == MIN_BRUSH_SIZE
    assert event_count[0] == 2

    labels.brush_size = -1
    assert labels.brush_size == MIN_BRUSH_SIZE
    assert event_count[0] == 2


def test_foreground_background_color_sync(labels_data_4d):
    """Test that foreground/background label and color preview stay in sync."""
    labels = Labels(labels_data_4d)

    labels.selected_label = 2
    foreground_color = labels._selected_color
    assert foreground_color is not None
    assert labels._prev_selected_label is None

    labels.selected_label = labels.colormap.background_value
    assert labels._selected_color is None
    assert labels._prev_selected_label == 2

    swap_selected_and_background_labels(labels)
    assert labels.selected_label == 2
    assert labels._selected_color == foreground_color
    assert labels._prev_selected_label is None

    go_to_background_label(labels)
    assert labels.selected_label == labels.colormap.background_value
    assert labels._selected_color is None
    assert labels._prev_selected_label == 2

    swap_selected_and_background_labels(labels)
    assert labels.selected_label == 2
    assert labels._selected_color == foreground_color


def test_new_label_triggers_color_update(labels_data_4d):
    """Test that new_label triggers proper color update and event."""
    labels = Labels(labels_data_4d)

    event_count = [0]
    captured_label = [None]
    captured_color = [None]

    def on_selected_label_change():
        event_count[0] += 1
        captured_label[0] = labels.selected_label
        captured_color[0] = labels._selected_color

    labels.events.selected_label.connect(on_selected_label_change)

    labels.selected_label = 1
    assert event_count[0] == 1
    assert captured_label[0] == 1
    assert captured_color[0] is not None

    new_label(labels)
    assert event_count[0] == 2
    assert captured_label[0] == 4
    assert captured_color[0] is not None
    assert captured_color[0] != labels.get_color(1)


def test_go_to_background_triggers_color_update(labels_data_4d):
    """Test that go_to_background_label triggers proper color update."""
    labels = Labels(labels_data_4d)

    event_count = [0]

    def on_selected_label_change():
        event_count[0] += 1

    labels.events.selected_label.connect(on_selected_label_change)

    labels.selected_label = 3
    assert event_count[0] == 1
    assert labels._selected_color is not None

    go_to_background_label(labels)
    assert event_count[0] == 2
    assert labels._selected_color is None
    assert labels._prev_selected_label == 3

    go_to_background_label(labels)
    assert event_count[0] == 2


def test_all_brush_size_paths_consistent():
    """Test that all brush_size modification paths are consistent."""
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    labels.brush_size = 50
    assert labels.brush_size == 50

    labels.brush_size = MIN_BRUSH_SIZE - 10
    assert labels.brush_size == MIN_BRUSH_SIZE

    labels.brush_size = MAX_BRUSH_SIZE + 10
    assert labels.brush_size == MAX_BRUSH_SIZE

    labels.brush_size = 5.7
    assert labels.brush_size == 5

    labels.brush_size = 5.9
    assert labels.brush_size == 5


def test_brush_size_keyboard_shortcuts_consistency(monkeypatch):
    """Test that keyboard shortcuts for brush size have consistent boundary behavior."""
    show_info_mock = Mock()
    monkeypatch.setattr(
        _labels_key_bindings, 'show_info', show_info_mock
    )
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    labels.brush_size = 10
    decrease_brush_size(labels)
    assert labels.brush_size == 9
    show_info_mock.assert_not_called()

    increase_brush_size(labels)
    assert labels.brush_size == 10
    show_info_mock.assert_not_called()

    labels.brush_size = MIN_BRUSH_SIZE
    decrease_brush_size(labels)
    assert labels.brush_size == MIN_BRUSH_SIZE
    show_info_mock.assert_called_once()
    assert 'minimum' in show_info_mock.call_args_list[0][0][0]
    show_info_mock.reset_mock()

    labels.brush_size = MAX_BRUSH_SIZE
    increase_brush_size(labels)
    assert labels.brush_size == MAX_BRUSH_SIZE
    show_info_mock.assert_called_once()
    assert 'maximum' in show_info_mock.call_args_list[0][0][0]


def test_label_selection_shortcuts_consistency(monkeypatch):
    """Test that label selection shortcuts have consistent behavior with color updates."""
    show_warning_mock = Mock()
    monkeypatch.setattr(
        _labels_key_bindings, 'show_warning', show_warning_mock
    )
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    event_count = [0]
    def count_event():
        event_count[0] += 1
    labels.events.selected_label.connect(count_event)

    labels.selected_label = 5
    color_5 = labels._selected_color
    assert event_count[0] == 1
    assert color_5 is not None

    decrease_label_id(labels)
    assert labels.selected_label == 4
    assert event_count[0] == 2
    assert labels._selected_color is not None
    assert labels._selected_color != color_5

    increase_label_id(labels)
    assert labels.selected_label == 5
    assert event_count[0] == 3
    assert labels._selected_color == color_5


def test_all_label_modification_paths_trigger_events(labels_data_4d):
    """Test that all label modification paths trigger selected_label events and color updates."""
    labels = Labels(labels_data_4d)

    event_count = [0]
    captured_states = []

    def on_selected_label_change():
        event_count[0] += 1
        captured_states.append({
            'selected_label': labels.selected_label,
            'selected_color': labels._selected_color,
            'prev_selected_label': labels._prev_selected_label,
        })

    labels.events.selected_label.connect(on_selected_label_change)

    labels.selected_label = 2
    assert event_count[0] == 1
    assert captured_states[-1]['selected_label'] == 2
    assert captured_states[-1]['selected_color'] is not None
    assert captured_states[-1]['prev_selected_label'] is None

    swap_selected_and_background_labels(labels)
    assert event_count[0] == 2
    assert captured_states[-1]['selected_label'] == labels.colormap.background_value
    assert captured_states[-1]['selected_color'] is None
    assert captured_states[-1]['prev_selected_label'] == 2

    swap_selected_and_background_labels(labels)
    assert event_count[0] == 3
    assert captured_states[-1]['selected_label'] == 2
    assert captured_states[-1]['selected_color'] is not None
    assert captured_states[-1]['prev_selected_label'] is None

    go_to_background_label(labels)
    assert event_count[0] == 4
    assert captured_states[-1]['selected_label'] == labels.colormap.background_value
    assert captured_states[-1]['selected_color'] is None
    assert captured_states[-1]['prev_selected_label'] == 2

    new_label(labels)
    assert event_count[0] == 5
    assert captured_states[-1]['selected_label'] == 4
    assert captured_states[-1]['selected_color'] is not None
    assert captured_states[-1]['prev_selected_label'] is None


def test_background_label_color_behavior(labels_data_4d):
    """Test that background label (0) has consistent color behavior across all operations."""
    labels = Labels(labels_data_4d)

    labels.selected_label = 3
    assert labels._selected_color is not None
    assert labels._prev_selected_label is None

    labels.selected_label = labels.colormap.background_value
    assert labels._selected_color is None
    assert labels._prev_selected_label == 3

    go_to_background_label(labels)
    assert labels._selected_color is None
    assert labels._prev_selected_label == 3

    swap_selected_and_background_labels(labels)
    assert labels._selected_color is not None
    assert labels.selected_label == 3
    assert labels._prev_selected_label is None

    swap_selected_and_background_labels(labels)
    assert labels._selected_color is None
    assert labels._prev_selected_label == 3


def test_brush_size_boundary_messages_consistent(monkeypatch):
    """Test that all brush size boundary messages are consistent across paths."""
    show_info_mock = Mock()
    monkeypatch.setattr(
        _labels_key_bindings, 'show_info', show_info_mock
    )
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    labels.brush_size = MIN_BRUSH_SIZE
    decrease_brush_size(labels)
    min_message = show_info_mock.call_args_list[0][0][0]
    assert 'minimum' in min_message
    assert str(MIN_BRUSH_SIZE) in min_message
    show_info_mock.reset_mock()

    labels.brush_size = MAX_BRUSH_SIZE
    increase_brush_size(labels)
    max_message = show_info_mock.call_args_list[0][0][0]
    assert 'maximum' in max_message
    assert str(MAX_BRUSH_SIZE) in max_message


def test_selected_label_setter_idempotent():
    """Test that setting selected_label to same value does not trigger events."""
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    event_count = [0]
    def count_event():
        event_count[0] += 1
    labels.events.selected_label.connect(count_event)

    labels.selected_label = 5
    assert event_count[0] == 1

    labels.selected_label = 5
    assert event_count[0] == 1

    labels.selected_label = labels.colormap.background_value
    assert event_count[0] == 2

    labels.selected_label = labels.colormap.background_value
    assert event_count[0] == 2


def test_brush_size_setter_idempotent():
    """Test that setting brush_size to same value (after clamping) does not trigger events."""
    labels = Labels(np.zeros((10, 10), dtype=np.uint8))

    event_count = [0]
    def count_event():
        event_count[0] += 1
    labels.events.brush_size.connect(count_event)

    labels.brush_size = 50
    assert event_count[0] == 1

    labels.brush_size = 50
    assert event_count[0] == 1

    labels.brush_size = MIN_BRUSH_SIZE
    assert event_count[0] == 2

    labels.brush_size = MIN_BRUSH_SIZE - 10
    assert event_count[0] == 2

    labels.brush_size = MAX_BRUSH_SIZE
    assert event_count[0] == 3

    labels.brush_size = MAX_BRUSH_SIZE + 10
    assert event_count[0] == 3
