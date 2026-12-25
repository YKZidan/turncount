// From a surface prediction to a graph of sheet pieces. SPDX-License-Identifier: MIT
//
// The volume is cut into cubic cells. Every sheet that crosses a cell becomes a node with a
// position and an outward normal. "Same sheet" links join nodes that lie on one continuous surface,
// "next sheet" links join a node to the one a turn further out or in.
#pragma once
#include <numeric>
#include <utility>

#include "settings.hpp"
#include "volume.hpp"

namespace turncount {

// The sheet normal and the winding density, read at positions of the surface prediction.
struct DirectionField {
    ChunkedVolume normal_x, normal_y, density;
    float to_field[3][4];     // prediction voxel (z, y, x, 1) -> voxel of the field's own scan
    float voxel;              // edge of a voxel of the three volumes, in voxels of that scan
    float gain;               // turns per prediction voxel for one count of `density`

    Vec3 map(Vec3 p) const {
        const auto& m = to_field;
        return {m[0][0] * p.z + m[0][1] * p.y + m[0][2] * p.x + m[0][3],
                m[1][0] * p.z + m[1][1] * p.y + m[1][2] * p.x + m[1][3],
                m[2][0] * p.z + m[2][1] * p.y + m[2][2] * p.x + m[2][3]};
    }

    uint8_t nearest(const ChunkedVolume& volume, Vec3 q) const {
        return volume.get(std::lrint(q.z / voxel), std::lrint(q.y / voxel),
                          std::lrint(q.x / voxel));
    }

    // False where the field is not defined. The sign of the normal is arbitrary.
    bool read(Vec3 p, Vec3& normal, float& turns_per_voxel) const {
        const Vec3 q = map(p);
        const uint8_t count = nearest(density, q);
        if (!count) return false;
        turns_per_voxel = count * gain;
        const float x = (nearest(normal_x, q) - 128.f) / 127.f;
        const float y = (nearest(normal_y, q) - 128.f) / 127.f;
        const float z = std::sqrt(std::max(0.f, 1.f - x * x - y * y));
        // a normal goes back through the transpose of the map
        const auto& m = to_field;
        normal = unit({m[0][0] * z + m[1][0] * y + m[2][0] * x,
                       m[0][1] * z + m[1][1] * y + m[2][1] * x,
                       m[0][2] * z + m[1][2] * y + m[2][2] * x});
        return true;
    }
};

// The centre line of the scroll, sorted by z.
struct Axis {
    std::vector<float> z, y, x;

    Vec3 at(float height) const {
        const size_t i = std::upper_bound(z.begin(), z.end(), height) - z.begin();
        if (i == 0) return {height, y[0], x[0]};
        if (i == z.size()) return {height, y.back(), x.back()};
        const float w = (height - z[i - 1]) / (z[i] - z[i - 1]);
        return {height, y[i - 1] + w * (y[i] - y[i - 1]), x[i - 1] + w * (x[i] - x[i - 1])};
    }
};

struct Node {
    Vec3 position;
    Vec3 normal;        // unit length, pointing out of the scroll
    float thickness;    // voxels along the normal
    float area;         // share of the cell's cross-section that is covered
    float outward;      // cosine between the normal and the direction away from the axis
    float density;      // turns per voxel
};

// A link says that node b lies `turns` turns outside node a.
struct Link {
    int32_t a, b;
    int8_t turns;       // 0 for "same sheet"
    float score;        // same sheet: share of the way with surface; next sheet: how clean it is
    float span;         // next sheet: density integral across the gap, in units of a usual gap
};

// Nodes sorted by cell, so that those near a place are found quickly.
struct NodeGrid {
    int cell = 20;
    int64_t z0 = 0, cells_z = 0, cells_y = 0, cells_x = 0;
    std::vector<Node> nodes;
    std::vector<int64_t> first;     // first node of every cell, one entry more than there are cells

    // Calls visit(index) for the nodes in the cell of p and the 26 cells around it.
    template <class Visit>
    void near(Vec3 p, Visit&& visit) const {
        const int64_t k = ((int64_t)std::floor(p.z) - z0) / cell;
        const int64_t j = (int64_t)std::floor(p.y) / cell;
        const int64_t i = (int64_t)std::floor(p.x) / cell;
        const auto from = [](int64_t c) { return std::max<int64_t>(0, c - 1); };
        const auto to = [](int64_t c, int64_t cells) { return std::min(cells - 1, c + 1); };
        for (int64_t c = from(k); c <= to(k, cells_z); ++c) {
            for (int64_t b = from(j); b <= to(j, cells_y); ++b) {
                for (int64_t a = from(i); a <= to(i, cells_x); ++a) {
                    const int64_t id = (c * cells_y + b) * cells_x + a;
                    for (int64_t n = first[id]; n < first[id + 1]; ++n) visit((int32_t)n);
                }
            }
        }
    }
};

// Is there surface within `tolerance` voxels of p, looking both ways along n?
inline bool has_surface(const ChunkedVolume& surface, Vec3 p, Vec3 n, float tolerance) {
    for (float t = 0; t <= tolerance; t += 1.f) {
        const Vec3 a = p + n * t;
        const Vec3 b = p - n * t;
        if (surface.get(std::lrint(a.z), std::lrint(a.y), std::lrint(a.x))) return true;
        if (surface.get(std::lrint(b.z), std::lrint(b.y), std::lrint(b.x))) return true;
    }
    return false;
}

// A run of layers across a cell that belongs to one sheet: [begin, end).
struct LayerRun {
    int end;
    bool split;     // ended at a dip between two sheets instead of at an empty layer
};

// A run ends where the count falls below the floor. It also ends at a dip: below half of a top it
// has passed, with a clear rise still to come.
inline LayerRun find_run(const std::vector<float>& count, int begin, float floor) {
    const int layers = (int)count.size();
    float top = 0;
    int j = begin;
    for (; j < layers && count[j] >= floor; ++j) {
        top = std::max(top, count[j]);
        const bool dip = count[j] < settings::SPLIT_BELOW * top;
        if (dip && j + 1 < layers && count[j + 1] > count[j]) {
            float later = 0;
            for (int k = j; k < layers && count[k] >= floor; ++k) later = std::max(later, count[k]);
            if (later > settings::SPLIT_RISE * count[j]) return {j, true};
        }
    }
    return {j, false};
}

// Finds the sheets among the surface voxels of one cell: the peaks of the voxel count along the
// normal. Calls emit(position, thickness, area) for each.
template <class Emit>
void split_into_sheets(const std::vector<Vec3>& voxels, Vec3 middle, Vec3 normal, int cell,
                       float min_area, Emit&& emit) {
    const int layers = 2 * cell + 4;        // enough for the diagonal of a cell
    const auto layer_of = [&](Vec3 v) {
        const float along = dot(v - middle, normal) + layers / 2.f;
        return std::clamp((int)std::floor(along), 0, layers - 1);
    };
    std::vector<float> raw(layers, 0.f);
    for (Vec3 v : voxels) ++raw[layer_of(v)];
    std::vector<float> count(layers);
    for (int h = 0; h < layers; ++h) {
        count[h] = 0.25f * raw[std::max(0, h - 1)] + 0.5f * raw[h] +
                   0.25f * raw[std::min(layers - 1, h + 1)];
    }

    const float floor = settings::COUNT_FLOOR * cell * cell;
    for (int h = 0; h < layers;) {
        if (count[h] < floor) {
            ++h;
            continue;
        }
        const LayerRun run = find_run(count, h, floor);
        Vec3 sum{0, 0, 0};
        float members = 0;
        for (Vec3 v : voxels) {
            const int layer = layer_of(v);
            if (layer >= h - 1 && layer <= run.end) {
                sum = sum + v;
                ++members;
            }
        }
        const float peak = *std::max_element(count.begin() + h, count.begin() + run.end);
        const float area = peak / (cell * cell);
        if (members > 0 && area >= min_area) {
            emit(sum * (1.f / members), (float)(run.end - h), area);
        }
        h = std::max(run.end, h + 1);
        if (run.split) ++h;
    }
}

// Finds the sheets in every cell of the slices z0 to z1.
inline NodeGrid build_nodes(const ChunkedVolume& surface, const DirectionField& field,
                            const Axis& axis, int64_t z0, int64_t z1, int64_t size_y,
                            int64_t size_x, int cell, float min_area, int threads) {
    NodeGrid grid;
    grid.cell = cell;
    grid.z0 = z0;
    grid.cells_z = (z1 - z0 + cell - 1) / cell;
    grid.cells_y = (size_y + cell - 1) / cell;
    grid.cells_x = (size_x + cell - 1) / cell;
    const int64_t cells = grid.cells_z * grid.cells_y * grid.cells_x;
    using Found = std::pair<int64_t, Node>;
    std::vector<std::vector<Found>> parts(threads);

    parallel_for(threads, cells, grid.cells_x * 4, [&](int64_t begin, int64_t end, int thread) {
        std::vector<Vec3> voxels;
        for (int64_t id = begin; id < end; ++id) {
            const int64_t k = id / (grid.cells_y * grid.cells_x);
            const int64_t j = id / grid.cells_x % grid.cells_y;
            const int64_t i = id % grid.cells_x;
            const Vec3 low{(float)(z0 + k * cell), (float)(j * cell), (float)(i * cell)};
            const Vec3 middle = low + Vec3{cell / 2.f, cell / 2.f, cell / 2.f};

            voxels.clear();
            for (int dz = 0; dz < cell && low.z + dz < z1; ++dz) {
                for (int dy = 0; dy < cell; ++dy) {
                    uint32_t row = surface.row_bits((int64_t)low.z + dz, (int64_t)low.y + dy,
                                                    (int64_t)low.x, cell);
                    for (; row; row &= row - 1) {
                        voxels.push_back({low.z + dz, low.y + dy, low.x + __builtin_ctz(row)});
                    }
                }
            }
            if ((int)voxels.size() < cell * cell / settings::MIN_VOXELS_DIVISOR) continue;

            Vec3 normal;
            float density;
            if (!field.read(middle, normal, density)) {
                // the field may start just beside the middle: try the centre of the voxels
                Vec3 sum{0, 0, 0};
                for (Vec3 v : voxels) sum = sum + v;
                if (!field.read(sum * (1.f / voxels.size()), normal, density)) continue;
            }
            const Vec3 centre = axis.at(middle.z);
            float outward = dot(normal, unit({0, middle.y - centre.y, middle.x - centre.x}));
            if (outward < 0) {
                normal = normal * -1.f;
                outward = -outward;
            }
            split_into_sheets(voxels, middle, normal, cell, min_area,
                              [&](Vec3 position, float thickness, float area) {
                                  const Node node{position, normal, thickness,
                                                  area,     outward, density};
                                  parts[thread].push_back({id, node});
                              });
        }
    });

    std::vector<Found> all;
    for (auto& part : parts) all.insert(all.end(), part.begin(), part.end());
    std::stable_sort(all.begin(), all.end(),
                     [](const Found& a, const Found& b) { return a.first < b.first; });
    grid.first.assign(cells + 1, 0);
    grid.nodes.reserve(all.size());
    for (const Found& found : all) {
        ++grid.first[found.first + 1];
        grid.nodes.push_back(found.second);
    }
    std::partial_sum(grid.first.begin(), grid.first.end(), grid.first.begin());
    return grid;
}

// Share of the straight way from a to b that has surface within reach.
inline float contact(const ChunkedVolume& surface, const Node& a, const Node& b) {
    const Vec3 way = b.position - a.position;
    const int steps = std::max(1, (int)std::ceil(length(way)));
    int hits = 0;
    for (int i = 0; i <= steps; ++i) {
        const float t = (float)i / steps;
        const Vec3 normal = unit(a.normal * (1 - t) + b.normal * t);
        hits += has_surface(surface, a.position + way * t, normal, settings::SHEET_TOLERANCE);
    }
    return (float)hits / (steps + 1);
}

// Links between neighbouring nodes that lie in each other's tangent plane with surface in between.
inline std::vector<Link> find_sheet_links(const NodeGrid& grid, const ChunkedVolume& surface,
                                          float min_contact, int threads) {
    using namespace settings;
    std::vector<std::vector<Link>> parts(threads);
    const int64_t count = (int64_t)grid.nodes.size();
    parallel_for(threads, count, 2048, [&](int64_t begin, int64_t end, int thread) {
        for (int64_t i = begin; i < end; ++i) {
            const Node& a = grid.nodes[i];
            grid.near(a.position, [&](int32_t j) {
                if (j <= i) return;
                const Node& b = grid.nodes[j];
                const Vec3 way = b.position - a.position;
                const float distance = length(way);
                if (distance < 1 || distance > SHEET_REACH * grid.cell) return;
                const float cosine = dot(a.normal, b.normal);
                if (std::fabs(cosine) < SHEET_MIN_COSINE) return;
                // on a smoothly bent sheet the offsets from the two tangent planes cancel
                const float from_a = dot(a.normal, way);
                const float from_b = dot(b.normal, way) * (cosine < 0 ? -1.f : 1.f);
                const float offset = 0.5f * (from_a + from_b);
                const float max_offset = SHEET_OFFSET + SHEET_OFFSET_SLOPE * distance;
                const float max_from_a = SHEET_ONE_OFFSET + SHEET_ONE_OFFSET_SLOPE * distance;
                if (std::fabs(offset) > max_offset || std::fabs(from_a) > max_from_a) return;
                const float share = contact(surface, a, b);
                if (share < min_contact) return;
                parts[thread].push_back({(int32_t)i, j, 0, share, 0.f});
            });
        }
    });
    std::vector<Link> links;
    for (auto& part : parts) links.insert(links.end(), part.begin(), part.end());
    return links;
}

struct Landing {
    Vec3 position;      // middle of the next sheet
    float integral;     // of the density along the way, in turns
    bool found;
};

// Walks from a node along the normal (sign +1: outwards) to the middle of the next sheet.
inline Landing walk_to_next_sheet(const ChunkedVolume& surface, const DirectionField& field,
                                  const Node& start, float sign, float max_integral) {
    using namespace settings;
    enum { LEAVING, IN_GAP, ARRIVED } state = LEAVING;
    Vec3 p = start.position;
    Vec3 direction = start.normal * sign;
    float density = start.density;
    float integral = 0;
    float walked = 0;
    int clear = 0;                  // steps without surface in a row
    Vec3 entry{};                   // where the walk met the next sheet
    float entry_integral = 0;
    float entry_walked = 0;
    const float max_length =
        std::min(2.f * max_integral / std::max(WALK_MIN_DENSITY, density), WALK_MAX_LENGTH);

    for (int i = 0; integral < max_integral && walked < max_length; ++i) {
        if (i % WALK_NORMAL_EVERY == 0) {
            Vec3 normal;
            float here;
            if (field.read(p, normal, here)) {
                if (dot(normal, direction) < 0) normal = normal * -1.f;
                if (dot(normal, direction) > WALK_TURN_COSINE) {
                    direction = unit(direction * 0.5f + normal * 0.5f);
                }
                density = here;
            }
        }
        p = p + direction * WALK_STEP;
        walked += WALK_STEP;
        integral += density * WALK_STEP;
        const bool on_surface = has_surface(surface, p, direction, 0.f);

        if (state == IN_GAP) {
            if (on_surface) {
                state = ARRIVED;
                entry = p;
                entry_integral = integral;
                entry_walked = walked;
                clear = 0;
            }
            continue;
        }
        clear = on_surface ? 0 : clear + 1;
        const bool sheet_ended = clear >= WALK_CLEAR_STEPS;
        if (state == LEAVING) {
            if (sheet_ended) state = IN_GAP;
        } else if (sheet_ended) {
            const float middle = 0.5f * (walked - WALK_CLEAR_LENGTH - entry_walked);
            return {entry + direction * middle, entry_integral + middle * density, true};
        } else if (walked - entry_walked > WALK_MAX_SHEET) {
            return {entry + direction * 2.f, entry_integral, true};     // stacked: stay in front
        }
    }
    return {p, integral, false};
}

// Links from every node to the next sheet outwards and inwards. `usual_gap` is the density integral
// of a typical single gap; the density volumes are off by a factor that differs between scrolls.
inline std::vector<Link> find_step_links(const NodeGrid& grid, const ChunkedVolume& surface,
                                         const DirectionField& field, float usual_gap,
                                         int threads) {
    using namespace settings;
    std::vector<std::vector<Link>> parts(threads);
    const int64_t count = (int64_t)grid.nodes.size();
    parallel_for(threads, count, 2048, [&](int64_t begin, int64_t end, int thread) {
        for (int64_t i = begin; i < end; ++i) {
            for (int sign : {1, -1}) {
                const Landing landing = walk_to_next_sheet(
                    surface, field, grid.nodes[i], (float)sign, WALK_MAX_UNITS * usual_gap);
                if (!landing.found) continue;
                // the node of that sheet closest to where the walk arrived
                int32_t best = -1;
                float best_cost = 1e9f;
                grid.near(landing.position, [&](int32_t j) {
                    if (j == i) return;
                    const Vec3 way = grid.nodes[j].position - landing.position;
                    const float offset = dot(grid.nodes[j].normal, way);
                    const float along = std::sqrt(std::max(0.f, dot(way, way) - offset * offset));
                    if (std::fabs(offset) > LAND_OFFSET + LAND_OFFSET_SLOPE * along) return;
                    if (along > LAND_REACH * grid.cell) return;
                    const float cost = along + LAND_OFFSET_COST * std::fabs(offset);
                    if (cost < best_cost) {
                        best_cost = cost;
                        best = j;
                    }
                });
                if (best < 0) continue;
                const float span = std::max(0.05f, landing.integral / usual_gap);
                const int turns = span > DOUBLE_GAP ? 2 : 1;
                const float deviation = std::log(span / turns);
                const float clean =
                    std::exp(-deviation * deviation / (2 * STEP_SPREAD * STEP_SPREAD));
                const float score = clean * (turns == 2 ? DOUBLE_GAP_SCORE : 1.f);
                parts[thread].push_back({(int32_t)i, best, (int8_t)(sign * turns), score, span});
            }
        }
    });
    std::vector<Link> links;
    for (auto& part : parts) links.insert(links.end(), part.begin(), part.end());
    return links;
}

// Gives every normal the outward sign that its neighbours agree on, because the direction away from
// the axis is wrong where a scroll is crushed. Every node holds a number between -1 and 1; sweeps
// replace it by the weighted mean of its neighbours and, with weight `pull`, of where it started.
// Returns how many normals were turned round.
inline int64_t orient_normals(NodeGrid& grid, const std::vector<Link>& sheet,
                              std::vector<Link>& steps, float pull, int sweeps) {
    const int64_t n = (int64_t)grid.nodes.size();
    auto each_link = [&](auto&& visit) {
        for (const Link& link : sheet) visit(link, link.score);
        for (const Link& link : steps) visit(link, settings::STEP_VOTE * link.score);
    };
    std::vector<int64_t> first(n + 1, 0);
    each_link([&](const Link& link, float) {
        ++first[link.a + 1];
        ++first[link.b + 1];
    });
    std::partial_sum(first.begin(), first.end(), first.begin());
    std::vector<int32_t> neighbour(first.back());
    std::vector<float> vote(first.back());
    std::vector<int64_t> next(first.begin(), first.end() - 1);
    each_link([&](const Link& link, float weight) {
        const bool agree = dot(grid.nodes[link.a].normal, grid.nodes[link.b].normal) >= 0;
        const float signed_weight = agree ? weight : -weight;
        neighbour[next[link.a]] = link.b;
        vote[next[link.a]++] = signed_weight;
        neighbour[next[link.b]] = link.a;
        vote[next[link.b]++] = signed_weight;
    });

    std::vector<float> value(n), start(n);
    for (int64_t i = 0; i < n; ++i) value[i] = start[i] = grid.nodes[i].outward;
    for (int sweep = 0; sweep < sweeps; ++sweep) {
        for (int64_t q = 0; q < n; ++q) {
            const int64_t i = sweep & 1 ? n - 1 - q : q;
            float sum = pull * start[i];
            float weight = pull;
            for (int64_t t = first[i]; t < first[i + 1]; ++t) {
                sum += vote[t] * value[neighbour[t]];
                weight += std::fabs(vote[t]);
            }
            value[i] = sum / weight;
        }
    }

    int64_t turned = 0;
    for (int64_t i = 0; i < n; ++i) {
        if (value[i] >= 0) continue;
        Node& node = grid.nodes[i];
        node.normal = node.normal * -1.f;
        node.outward = -node.outward;
        ++turned;
    }
    for (Link& link : steps) {
        if (value[link.a] < 0) link.turns = (int8_t)-link.turns;
    }
    return turned;
}

// For every node the nodes it shares a sheet with, sorted.
struct Neighbours {
    std::vector<int64_t> first;
    std::vector<int32_t> list;

    Neighbours(int64_t n, const std::vector<Link>& links) : first(n + 1, 0) {
        for (const Link& link : links) {
            ++first[link.a + 1];
            ++first[link.b + 1];
        }
        std::partial_sum(first.begin(), first.end(), first.begin());
        list.resize(first.back());
        std::vector<int64_t> next(first.begin(), first.end() - 1);
        for (const Link& link : links) {
            list[next[link.a]++] = link.b;
            list[next[link.b]++] = link.a;
        }
        for (int64_t i = 0; i < n; ++i) {
            std::sort(list.begin() + first[i], list.begin() + first[i + 1]);
        }
    }

    bool joined(int32_t a, int32_t b) const {
        const auto begin = list.begin() + first[a];
        const auto end = list.begin() + first[a + 1];
        return a == b || std::binary_search(begin, end, b);
    }
};

// Support of a link: how many small loops of links around it close, minus twice how many do not.
// A sheet link a-b closes a loop when the next sheets of a and b are joined as well. A step a->b
// closes one with every sheet neighbour of a whose own step arrives on the sheet of b.
inline void count_support(int64_t n, const std::vector<Link>& sheet, const std::vector<Link>& steps,
                          int threads, std::vector<int8_t>& sheet_support,
                          std::vector<int8_t>& step_support) {
    const Neighbours same(n, sheet);
    std::vector<int32_t> outer(n, -1), inner(n, -1);
    for (const Link& link : steps) {
        if (std::abs(link.turns) == 1) (link.turns > 0 ? outer : inner)[link.a] = link.b;
    }
    sheet_support.assign(sheet.size(), 0);
    step_support.assign(steps.size(), 0);

    parallel_for(threads, (int64_t)sheet.size(), 8192, [&](int64_t begin, int64_t end, int) {
        for (int64_t i = begin; i < end; ++i) {
            const int32_t a = sheet[i].a;
            const int32_t b = sheet[i].b;
            int support = 0;
            for (const auto* next : {&outer, &inner}) {
                const int32_t from_a = (*next)[a];
                const int32_t from_b = (*next)[b];
                if (from_a < 0 || from_b < 0) continue;
                if (same.joined(from_a, from_b)) ++support;
                if (same.joined(from_a, b) || same.joined(from_b, a)) support -= 2;
            }
            sheet_support[i] = (int8_t)support;
        }
    });

    parallel_for(threads, (int64_t)steps.size(), 8192, [&](int64_t begin, int64_t end, int) {
        for (int64_t i = begin; i < end; ++i) {
            const Link& step = steps[i];
            if (std::abs(step.turns) != 1) continue;
            const auto& onward = step.turns > 0 ? outer : inner;
            const auto& back = step.turns > 0 ? inner : outer;
            int good = 0;
            int bad = 0;
            for (int64_t t = same.first[step.a]; t < same.first[step.a + 1]; ++t) {
                const int32_t beside = same.list[t];
                const int32_t landed = onward[beside];
                if (landed < 0) continue;
                if (same.joined(landed, step.b)) {
                    ++good;
                } else if (same.joined(landed, step.a) || same.joined(beside, step.b)) {
                    ++bad;
                }
            }
            if (back[step.b] >= 0 && same.joined(back[step.b], step.a)) good += 2;
            step_support[i] = (int8_t)std::clamp(good - 2 * bad, -100, 100);
        }
    });
}

}  // namespace turncount
