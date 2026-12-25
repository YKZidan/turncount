// Python bindings. SPDX-License-Identifier: MIT
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <memory>

#include "graph.hpp"
#include "solve.hpp"
#include "volume.hpp"

namespace py = pybind11;
using namespace turncount;

template <class T>
using Array = py::array_t<T, py::array::c_style | py::array::forcecast>;

// (list of chunks or None in z, y, x order, first layer, chunks per axis, size of a chunk, packed)
static ChunkedVolume to_volume(const py::tuple& t) {
    ChunkedVolume v;
    const auto chunks = t[0].cast<py::list>();
    const auto count = t[2].cast<std::array<int64_t, 3>>();
    const auto size = t[3].cast<std::array<int64_t, 3>>();
    v.first_layer = t[1].cast<int64_t>();
    v.count_z = count[0];
    v.count_y = count[1];
    v.count_x = count[2];
    v.chunk_z = size[0];
    v.chunk_y = size[1];
    v.chunk_x = size[2];
    v.packed = t[4].cast<bool>();
    if ((int64_t)chunks.size() != count[0] * count[1] * count[2]) {
        throw py::value_error("the number of chunks does not match the grid of chunks");
    }
    const int64_t bytes = size[0] * size[1] * (v.packed ? size[2] / 8 : size[2]);
    for (const auto& chunk : chunks) {
        if (chunk.is_none()) {
            v.chunks.push_back(nullptr);
            continue;
        }
        const auto data = py::cast<py::array_t<uint8_t, py::array::c_style>>(chunk);
        if (data.size() != bytes) throw py::value_error("a chunk has the wrong size");
        v.chunks.push_back(data.data());
    }
    return v;
}

// A table with one row per item, filled by fill(item, row).
template <class T, class Item, class Fill>
static py::array_t<T> table(const std::vector<Item>& items, int columns, Fill fill) {
    py::array_t<T> out(std::vector<py::ssize_t>{(py::ssize_t)items.size(), columns});
    T* row = out.mutable_data();
    for (const Item& item : items) {
        fill(item, row);
        row += columns;
    }
    return out;
}

template <class T, class Item, class Get>
static py::array_t<T> column(const std::vector<Item>& items, Get get) {
    py::array_t<T> out((py::ssize_t)items.size());
    T* value = out.mutable_data();
    for (const Item& item : items) *value++ = get(item);
    return out;
}

static py::array_t<int32_t> link_pairs(const std::vector<Link>& links) {
    return table<int32_t>(links, 2, [](const Link& link, int32_t* row) {
        row[0] = link.a;
        row[1] = link.b;
    });
}

// The nodes and links of one window of slices.
struct WindowGraph {
    py::object keep_alive;      // the chunks belong to Python
    ChunkedVolume surface;
    DirectionField field;
    Axis axis;
    int threads;
    NodeGrid grid;
    std::vector<Link> sheet, steps;
    std::vector<int8_t> sheet_support, step_support;
};

static std::unique_ptr<WindowGraph> make_graph(
    py::tuple surface, py::tuple normal_x, py::tuple normal_y, py::tuple density,
    std::array<std::array<float, 4>, 3> to_field, float field_voxel, float gain,
    std::vector<float> axis_z, std::vector<float> axis_y, std::vector<float> axis_x, int threads) {
    auto graph = std::make_unique<WindowGraph>();
    graph->keep_alive = py::make_tuple(surface, normal_x, normal_y, density);
    graph->surface = to_volume(surface);
    graph->field.normal_x = to_volume(normal_x);
    graph->field.normal_y = to_volume(normal_y);
    graph->field.density = to_volume(density);
    for (int i = 0; i < 3; ++i) {
        for (int j = 0; j < 4; ++j) graph->field.to_field[i][j] = to_field[i][j];
    }
    graph->field.voxel = field_voxel;
    graph->field.gain = gain;
    graph->axis = {axis_z, axis_y, axis_x};
    graph->threads = threads;
    return graph;
}

static size_t find_nodes(WindowGraph& graph, int64_t z0, int64_t z1, int64_t size_y, int64_t size_x,
                         int cell, float min_area) {
    if (cell < 2 || cell > 32) throw py::value_error("cell must be between 2 and 32");
    py::gil_scoped_release release;
    graph.grid = build_nodes(graph.surface, graph.field, graph.axis, z0, z1, size_y, size_x, cell,
                             min_area, graph.threads);
    return graph.grid.nodes.size();
}

static int64_t find_links(WindowGraph& graph, float usual_gap, float min_contact, float pull,
                          int sweeps) {
    py::gil_scoped_release release;
    graph.sheet = find_sheet_links(graph.grid, graph.surface, min_contact, graph.threads);
    graph.steps = find_step_links(graph.grid, graph.surface, graph.field, usual_gap, graph.threads);
    const int64_t turned = orient_normals(graph.grid, graph.sheet, graph.steps, pull, sweeps);
    count_support((int64_t)graph.grid.nodes.size(), graph.sheet, graph.steps, graph.threads,
                  graph.sheet_support, graph.step_support);
    return turned;
}

static py::array_t<float> node_table(const WindowGraph& graph) {
    return table<float>(graph.grid.nodes, 10, [](const Node& n, float* row) {
        const float values[10] = {n.position.z, n.position.y, n.position.x, n.normal.z, n.normal.y,
                                  n.normal.x,   n.thickness,  n.area,       n.outward,  n.density};
        std::copy(values, values + 10, row);
    });
}

static py::tuple sheet_links(const WindowGraph& graph) {
    return py::make_tuple(link_pairs(graph.sheet),
                          column<float>(graph.sheet, [](const Link& link) { return link.score; }),
                          column<int8_t>(graph.sheet_support, [](int8_t s) { return s; }));
}

static py::tuple step_links(const WindowGraph& graph) {
    return py::make_tuple(link_pairs(graph.steps),
                          column<int8_t>(graph.steps, [](const Link& link) { return link.turns; }),
                          column<float>(graph.steps, [](const Link& link) { return link.span; }),
                          column<int8_t>(graph.step_support, [](int8_t s) { return s; }));
}

static py::tuple join_in_order(int64_t nodes, Array<int32_t> pairs, Array<int32_t> turns) {
    const auto pair = pairs.unchecked<2>();
    const auto turn = turns.unchecked<1>();
    py::array_t<int32_t> part(nodes), difference(nodes);
    int32_t* part_of = part.mutable_data();
    int32_t* difference_of = difference.mutable_data();
    {
        py::gil_scoped_release release;
        Differences joined(nodes);
        for (py::ssize_t i = 0; i < pair.shape(0); ++i) {
            joined.join(pair(i, 0), pair(i, 1), turn(i));
        }
        for (int64_t i = 0; i < nodes; ++i) part_of[i] = joined.find((int32_t)i, difference_of[i]);
    }
    return py::make_tuple(part, difference);
}

static py::tuple settle_numbers(Array<int32_t> start, Array<int32_t> pairs, Array<int32_t> turns,
                                Array<float> too_few, Array<float> too_many, int rounds,
                                double enough, Array<uint8_t> held) {
    std::vector<int32_t> numbers(start.data(), start.data() + start.size());
    const std::vector<uint8_t> hold(held.data(), held.data() + held.size());
    if (!hold.empty() && hold.size() != numbers.size()) {
        throw py::value_error("held needs one entry per node, or none at all");
    }
    const auto pair = pairs.unchecked<2>();
    std::vector<Evidence> links(pair.shape(0));
    for (size_t i = 0; i < links.size(); ++i) {
        links[i] = {pair(i, 0), pair(i, 1), turns.data()[i], too_few.data()[i], too_many.data()[i]};
    }
    std::vector<double> costs;
    {
        py::gil_scoped_release release;
        costs = settle(numbers, links, rounds, enough, hold);
    }
    return py::make_tuple(py::array_t<int32_t>((py::ssize_t)numbers.size(), numbers.data()), costs);
}

static py::array_t<float> sample_trilinear(Array<float> points, py::dict chunks,
                                           std::array<int, 3> size, int threads) {
    ChunkMap map{size, {}};
    std::vector<Array<uint8_t>> keep_alive;
    for (const auto& item : chunks) {
        if (item.second.is_none()) continue;
        const auto k = item.first.cast<std::array<int64_t, 3>>();
        keep_alive.push_back(item.second.cast<Array<uint8_t>>());
        map.chunks[ChunkMap::key(k[0], k[1], k[2])] = keep_alive.back().data();
    }
    const int64_t count = points.shape(0);
    const float* point = points.data();
    py::array_t<float> out(count);
    float* value = out.mutable_data();
    {
        py::gil_scoped_release release;
        parallel_for(threads, count, 4096, [&](int64_t begin, int64_t end, int) {
            for (int64_t i = begin; i < end; ++i) value[i] = map.trilinear(point + 3 * i);
        });
    }
    return out;
}

PYBIND11_MODULE(_core, module) {
    module.doc() = "The parts of turncount that have to be fast.";

    py::class_<WindowGraph>(module, "WindowGraph", "Sheet pieces and links in one window.")
        .def(py::init(&make_graph), py::arg("surface"), py::arg("normal_x"), py::arg("normal_y"),
             py::arg("density"), py::arg("to_field"), py::arg("field_voxel"), py::arg("gain"),
             py::arg("axis_z"), py::arg("axis_y"), py::arg("axis_x"), py::arg("threads"))
        .def("find_nodes", &find_nodes, "Finds the sheets in every cell; returns their number.",
             py::arg("z0"), py::arg("z1"), py::arg("size_y"), py::arg("size_x"), py::arg("cell"),
             py::arg("min_area"))
        .def("find_links", &find_links,
             "Links the nodes and turns their normals outwards; returns how many normals turned.",
             py::arg("usual_gap"), py::arg("min_contact"), py::arg("pull"), py::arg("sweeps"))
        .def("nodes", &node_table,
             "One row per node: position zyx, normal zyx, thickness, area, outward, density.")
        .def("sheet_links", &sheet_links, "Same-sheet links: pairs, contact, support.")
        .def("step_links", &step_links, "Next-sheet links: pairs, turns, span, support.");

    module.def("join_in_order", &join_in_order,
               "Joins nodes along links in the given order, skipping links inside a part. Returns "
               "the part of every node and its difference from the root of that part.",
               py::arg("nodes"), py::arg("pairs"), py::arg("turns"));
    module.def("settle", &settle_numbers,
               "Whole numbers of least cost, starting from `start`, and the cost per round.",
               py::arg("start"), py::arg("pairs"), py::arg("turns"), py::arg("too_few"),
               py::arg("too_many"), py::arg("rounds"), py::arg("enough"),
               py::arg("held") = Array<uint8_t>(0));
    module.def("sample_trilinear", &sample_trilinear,
               "Values between the voxels of a volume given as {(k, j, i): chunk}.",
               py::arg("points"), py::arg("chunks"), py::arg("size"), py::arg("threads"));
}
