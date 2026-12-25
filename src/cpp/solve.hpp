// Whole numbers that contradict the least evidence. SPDX-License-Identifier: MIT
//
// Minimises  sum of w * |N[b] - N[a] - k|  over whole numbers N, with separate weights for too few
// and too many turns. The cost is convex, so repeatedly picking the best set of nodes to raise by
// one reaches the global minimum (Bioucas-Dias and Valadao, 2007). Every pick is a minimum cut,
// found with two growing search trees (Boykov and Kolmogorov, 2004).
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <numeric>
#include <vector>

namespace turncount {

// Minimum cut of a graph in which every node may pull to one of two sides.
//
// Two trees grow from the nodes with a pull, one per side, along arcs with room left. Where they
// touch, flow is pushed along the joined path. Nodes cut off by that look for a new parent in their
// tree or become free again. When nothing can grow any more, the trees are the two sides.
class MinCut {
public:
    MinCut(int64_t nodes, int64_t links) : nodes_(nodes) { arcs_.reserve(links * 2); }

    // Positive amounts pull node i to the raised side, negative ones to the other.
    void add_pull(int32_t i, float amount) { nodes_[i].pull += amount; }

    // Cost of cutting between i and j, for i raised without j and the other way round.
    void add_link(int32_t i, int32_t j, float i_without_j, float j_without_i) {
        const int32_t arc = (int32_t)arcs_.size();
        arcs_.push_back({j, nodes_[i].first_arc, i_without_j});
        arcs_.push_back({i, nodes_[j].first_arc, j_without_i});
        nodes_[i].first_arc = arc;
        nodes_[j].first_arc = arc + 1;
    }

    bool raised(int32_t i) const { return nodes_[i].parent != FREE && !nodes_[i].low; }

    void run() {
        for (int32_t i = 0; i < (int32_t)nodes_.size(); ++i) {
            Node& node = nodes_[i];
            if (std::fabs(node.pull) <= NOTHING) continue;
            node.low = node.pull < 0;
            node.parent = ROOT;
            node.depth = 1;
            enqueue(i);
        }
        int32_t current = -1;
        while (true) {
            int32_t i = current;
            if (i >= 0 && nodes_[i].parent == FREE) i = -1;
            if (i < 0) i = dequeue();
            if (i < 0) break;
            const int32_t bridge = grow(i);
            ++clock_;
            if (bridge < 0) {
                current = -1;
                continue;
            }
            current = i;            // it may touch the other tree in more places
            push_flow(bridge);
            adopt_orphans();
        }
    }

private:
    static constexpr float NOTHING = 1e-6f;     // room or pull below this counts as none
    // a node's parent is an arc towards it, or one of these
    static constexpr int32_t FREE = -1, ROOT = -2, ORPHAN = -3;

    struct Arc {
        int32_t head;       // the node it leads to
        int32_t next;       // next arc of the node it leaves
        float room;         // flow it can still take
    };
    struct Node {
        int32_t first_arc = -1;
        int32_t parent = FREE;
        int32_t checked = 0;    // clock time at which `depth` was known to be right
        int32_t depth = 0;      // steps to the root of its tree
        float pull = 0;
        bool low = false;       // which of the two trees
        bool queued = false;
    };

    std::vector<Node> nodes_;
    std::vector<Arc> arcs_;             // in pairs: arcs e and e ^ 1 are each other's reverse
    std::vector<int32_t> queue_, orphans_;
    size_t queue_head_ = 0;
    int32_t clock_ = 0;

    void enqueue(int32_t i) {
        if (nodes_[i].queued) return;
        nodes_[i].queued = true;
        queue_.push_back(i);
    }

    int32_t dequeue() {
        while (queue_head_ < queue_.size()) {
            const int32_t i = queue_[queue_head_++];
            nodes_[i].queued = false;
            if (queue_head_ > (1u << 20) && queue_head_ * 2 > queue_.size()) {
                queue_.erase(queue_.begin(), queue_.begin() + (int64_t)queue_head_);
                queue_head_ = 0;
            }
            if (nodes_[i].parent != FREE) return i;
        }
        return -1;
    }

    // Room for flow that leaves the raised tree or enters the low one through arc e of a tree node.
    float room_away(int32_t e, bool low) const { return arcs_[low ? e ^ 1 : e].room; }
    float room_towards(int32_t e, bool low) const { return arcs_[low ? e : e ^ 1].room; }

    // Takes in the free neighbours of i. Returns an arc from the raised to the low tree, or -1.
    int32_t grow(int32_t i) {
        const Node& node = nodes_[i];
        for (int32_t e = node.first_arc; e >= 0; e = arcs_[e].next) {
            if (room_away(e, node.low) <= NOTHING) continue;
            const int32_t j = arcs_[e].head;
            Node& other = nodes_[j];
            if (other.parent == FREE) {
                other.low = node.low;
                hang(other, e ^ 1, node.checked, node.depth + 1);
                enqueue(j);
            } else if (other.low != node.low) {
                return node.low ? e ^ 1 : e;
            } else if (other.checked <= node.checked && other.depth > node.depth) {
                hang(other, e ^ 1, node.checked, node.depth + 1);       // a shorter way to the root
            }
        }
        return -1;
    }

    static void hang(Node& node, int32_t parent, int32_t checked, int32_t depth) {
        node.parent = parent;
        node.checked = checked;
        node.depth = depth;
    }

    void make_orphan(int32_t i) {
        nodes_[i].parent = ORPHAN;
        orphans_.push_back(i);
    }

    // The arc that carries flow between a tree node and its parent, in the direction of the flow.
    int32_t flow_arc(const Node& node) const { return node.low ? node.parent : node.parent ^ 1; }

    // Limits `flow` to what the way from i to its root can take. Returns the root.
    int32_t limit_to_root(int32_t i, float& flow) const {
        while (nodes_[i].parent != ROOT) {
            flow = std::min(flow, arcs_[flow_arc(nodes_[i])].room);
            i = arcs_[nodes_[i].parent].head;
        }
        flow = std::min(flow, std::fabs(nodes_[i].pull));
        return i;
    }

    void push_to_root(int32_t i, float flow) {
        while (nodes_[i].parent != ROOT) {
            const int32_t arc = flow_arc(nodes_[i]);
            const int32_t up = arcs_[nodes_[i].parent].head;
            arcs_[arc ^ 1].room += flow;
            arcs_[arc].room -= flow;
            if (arcs_[arc].room <= NOTHING) make_orphan(i);
            i = up;
        }
        Node& root = nodes_[i];
        root.pull += root.low ? flow : -flow;
        if (root.low ? root.pull >= -NOTHING : root.pull <= NOTHING) make_orphan(i);
    }

    void push_flow(int32_t bridge) {
        const int32_t raised_end = arcs_[bridge ^ 1].head;
        const int32_t low_end = arcs_[bridge].head;
        float flow = arcs_[bridge].room;
        limit_to_root(raised_end, flow);
        limit_to_root(low_end, flow);
        arcs_[bridge ^ 1].room += flow;
        arcs_[bridge].room -= flow;
        push_to_root(raised_end, flow);
        push_to_root(low_end, flow);
    }

    // Steps from j to the root of its tree, or -1 if the way is broken.
    int32_t depth_of(int32_t j) {
        int32_t depth = 0;
        while (true) {
            Node& node = nodes_[j];
            if (node.checked == clock_) return depth + node.depth;
            ++depth;
            if (node.parent == ROOT) {
                node.checked = clock_;
                node.depth = 1;
                return depth;
            }
            if (node.parent == ORPHAN || node.parent == FREE) return -1;
            j = arcs_[node.parent].head;
        }
    }

    void remember_depth(int32_t j, int32_t depth) {
        while (nodes_[j].checked != clock_) {
            nodes_[j].checked = clock_;
            nodes_[j].depth = depth--;
            j = arcs_[nodes_[j].parent].head;
        }
    }

    // Hangs every orphan on the neighbour closest to the root, or sets it free.
    void adopt_orphans() {
        while (!orphans_.empty()) {
            const int32_t i = orphans_.back();
            orphans_.pop_back();
            Node& orphan = nodes_[i];
            int32_t best = FREE;
            int32_t best_depth = INT32_MAX;
            for (int32_t e = orphan.first_arc; e >= 0; e = arcs_[e].next) {
                if (room_towards(e, orphan.low) <= NOTHING) continue;
                const int32_t j = arcs_[e].head;
                if (nodes_[j].low != orphan.low || nodes_[j].parent == FREE) continue;
                const int32_t depth = depth_of(j);
                if (depth < 0) continue;
                if (depth < best_depth) {
                    best = e;
                    best_depth = depth;
                }
                remember_depth(j, depth);
            }
            if (best != FREE) {
                hang(orphan, best, clock_, best_depth + 1);
                continue;
            }
            orphan.parent = FREE;
            for (int32_t e = orphan.first_arc; e >= 0; e = arcs_[e].next) {
                const int32_t j = arcs_[e].head;
                const Node& other = nodes_[j];
                if (other.low != orphan.low || other.parent == FREE) continue;
                if (room_towards(e, orphan.low) > NOTHING) enqueue(j);
                if (other.parent >= 0 && arcs_[other.parent].head == i) make_orphan(j);
            }
        }
    }
};

// Evidence that N[b] - N[a] = k, with the cost of every turn too few and too many.
struct Evidence {
    int32_t a, b, k;
    float too_few, too_many;
};

inline double total_cost(const std::vector<int32_t>& N, const std::vector<Evidence>& links) {
    double cost = 0;
    for (const Evidence& link : links) {
        const int error = N[link.b] - N[link.a] - link.k;
        cost += error > 0 ? (double)link.too_many * error : (double)link.too_few * -error;
    }
    return cost;
}

// Changes N in place to the cheapest whole numbers and returns the cost before the first round and
// after every round. Nodes marked in `held` keep their value. Without held nodes raising is enough,
// because raising everything else is the same as lowering; with them, rounds that raise and rounds
// that lower take turns. Stops after `rounds`, at the minimum, or when a round gains less than the
// share `enough` of the cost.
inline std::vector<double> settle(std::vector<int32_t>& N, const std::vector<Evidence>& links,
                                  int rounds, double enough, const std::vector<uint8_t>& held) {
    const bool both_ways = !held.empty();
    const int patience = both_ways ? 2 : 1;
    double now = total_cost(N, links);
    std::vector<double> costs{now};
    int idle = 0;
    for (int round = 0; round < rounds; ++round) {
        const int change = both_ways && round % 2 == 1 ? -1 : 1;
        MinCut cut((int64_t)N.size(), (int64_t)links.size());
        for (const Evidence& link : links) {
            const int error = N[link.b] - N[link.a] - link.k;
            if (error != 0) {
                const float slope = (error > 0 ? link.too_many : -link.too_few) * (float)change;
                cut.add_pull(link.b, -slope);
                cut.add_pull(link.a, slope);
            } else if (change > 0) {
                cut.add_link(link.a, link.b, link.too_few, link.too_many);
            } else {
                cut.add_link(link.a, link.b, link.too_many, link.too_few);
            }
        }
        for (size_t i = 0; i < held.size(); ++i) {
            if (held[i]) cut.add_pull((int32_t)i, -1e12f);
        }
        cut.run();
        const std::vector<int32_t> before = N;
        for (size_t i = 0; i < N.size(); ++i) {
            if (cut.raised((int32_t)i) && !(both_ways && held[i])) N[i] += change;
        }
        const double next = total_cost(N, links);
        costs.push_back(next);
        bool gained = next < now - 1e-3;
        if (gained) {
            gained = now - next >= enough * now;
            now = next;
        } else if (next > now) {
            N = before;
        }
        idle = gained ? 0 : idle + 1;
        if (idle >= patience) break;
    }
    return costs;
}

// Union-find in which every node knows its difference from the root of its part.
class Differences {
public:
    explicit Differences(int64_t n) : parent_(n), to_parent_(n, 0), size_(n, 1) {
        std::iota(parent_.begin(), parent_.end(), 0);
    }

    // Root of node a, with difference = value(a) - value(root).
    int32_t find(int32_t a, int32_t& difference) {
        int32_t root = a;
        int32_t sum = 0;
        while (parent_[root] != root) {
            sum += to_parent_[root];
            root = parent_[root];
        }
        difference = sum;
        while (parent_[a] != root && a != root) {       // hang everything on the way on the root
            const int32_t up = parent_[a];
            const int32_t step = to_parent_[a];
            parent_[a] = root;
            to_parent_[a] = sum;
            sum -= step;
            a = up;
        }
        return root;
    }

    // Joins the parts of a and b so that value(b) - value(a) = k; does nothing inside one part.
    void join(int32_t a, int32_t b, int32_t k) {
        int32_t from_a, from_b;
        const int32_t root_a = find(a, from_a);
        const int32_t root_b = find(b, from_b);
        if (root_a == root_b) return;
        if (size_[root_a] >= size_[root_b]) {
            parent_[root_b] = root_a;
            to_parent_[root_b] = from_a + k - from_b;
            size_[root_a] += size_[root_b];
        } else {
            parent_[root_a] = root_b;
            to_parent_[root_a] = from_b - k - from_a;
            size_[root_b] += size_[root_a];
        }
    }

private:
    std::vector<int32_t> parent_, to_parent_, size_;
};

}  // namespace turncount
