"""Nodes and links of the compiled part on a small invented volume of parallel sheets."""
import numpy as np

from turncount import _core
from turncount.evidence import link_nodes
from turncount.volumes import pack_bits

SIZE = 160          # edge of the volume, in one chunk
GAP = 26            # voxels between two sheets
FIELD_VOXEL = 4


def parallel_sheets():
    """Sheets three voxels thick at right angles to x, right of an axis at x = 0."""
    volume = np.zeros((SIZE, SIZE, SIZE), np.uint8)
    sheets = np.arange(12, SIZE - 2, GAP)
    for x in sheets:
        volume[:, :, x - 1:x + 2] = 255
    small = SIZE // FIELD_VOXEL

    def field(value):
        chunk = np.full((small, small, small), value, np.uint8)
        return [chunk], 0, (1, 1, 1), chunk.shape, False

    graph = _core.WindowGraph(
        ([pack_bits(volume)], 0, (1, 1, 1), volume.shape, True),
        field(255), field(128), field(100),
        to_field=np.eye(3, 4).tolist(), field_voxel=FIELD_VOXEL, gain=1 / (100 * GAP),
        axis_z=[0.0, 200.0], axis_y=[80.0, 80.0], axis_x=[0.0, 0.0], threads=2,
    )
    graph.find_nodes(0, SIZE, SIZE, SIZE, cell=20, min_area=0.2)
    return graph, sheets


def test_every_sheet_gets_nodes_with_outward_normals():
    graph, sheets = parallel_sheets()
    link_nodes(graph)
    nodes = graph.nodes()
    whole = nodes[nodes[:, 7] > 0.9]        # cells that hold the full thickness of a sheet
    off = np.abs(whole[:, 2][:, None] - sheets).min(1)
    assert off.max() < 0.5
    assert set(np.abs(whole[:, 2][:, None] - sheets).argmin(1)) == set(range(len(sheets)))
    assert (nodes[:, 5] > 0.99).all()


def test_steps_lead_to_the_next_sheet_and_the_gap_is_measured():
    graph, _ = parallel_sheets()
    gap = link_nodes(graph)
    nodes = graph.nodes()
    pairs, turns, span, support = graph.step_links()
    clear = support > 6
    way = nodes[pairs[clear, 1], 2] - nodes[pairs[clear, 0], 2]
    np.testing.assert_allclose(way, turns[clear] * GAP, atol=1)
    np.testing.assert_allclose(np.median(span[clear]), 1, atol=0.05)
    np.testing.assert_allclose(gap, 1, atol=0.1)
    pairs, contact, _ = graph.sheet_links()
    assert np.abs(nodes[pairs[:, 1], 2] - nodes[pairs[:, 0], 2]).max() < 3
    assert contact.min() >= 0.6


def test_sampling_blends_the_eight_voxels():
    rng = np.random.default_rng(0)
    volume = rng.integers(0, 255, (8, 8, 8), np.uint8)
    chunks = {
        (k, j, i): volume[k * 4:k * 4 + 4, j * 4:j * 4 + 4, i * 4:i * 4 + 4].copy()
        for k, j, i in np.ndindex(2, 2, 2)
    }
    points = np.array([[1, 2, 3], [3.5, 3.5, 3.5], [2.25, 5, 1]], np.float32)
    values = _core.sample_trilinear(points, chunks, (4, 4, 4), 1)
    assert values[0] == volume[1, 2, 3]
    np.testing.assert_allclose(values[1], volume[3:5, 3:5, 3:5].mean(), rtol=1e-5)
    expected = 0.75 * volume[2, 5, 1] + 0.25 * volume[3, 5, 1]
    np.testing.assert_allclose(values[2], expected, rtol=1e-5)
