// Points, threads and volumes held as separate chunks. SPDX-License-Identifier: MIT
#pragma once
#include <algorithm>
#include <array>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <functional>
#include <thread>
#include <unordered_map>
#include <vector>

namespace turncount {

struct Vec3 {
    float z, y, x;
    Vec3 operator+(Vec3 o) const { return {z + o.z, y + o.y, x + o.x}; }
    Vec3 operator-(Vec3 o) const { return {z - o.z, y - o.y, x - o.x}; }
    Vec3 operator*(float s) const { return {z * s, y * s, x * s}; }
};

inline float dot(Vec3 a, Vec3 b) { return a.z * b.z + a.y * b.y + a.x * b.x; }

inline float length(Vec3 a) { return std::sqrt(dot(a, a)); }

inline Vec3 unit(Vec3 a) {
    const float n = length(a);
    return n > 1e-9f ? a * (1.f / n) : Vec3{0, 0, 0};
}

// Calls work(begin, end, thread) for blocks of `grain` items until all `count` items are done.
inline void parallel_for(int threads, int64_t count, int64_t grain,
                         const std::function<void(int64_t, int64_t, int)>& work) {
    std::atomic<int64_t> next{0};
    auto run = [&](int thread) {
        for (int64_t begin; (begin = next.fetch_add(grain)) < count;) {
            work(begin, std::min(count, begin + grain), thread);
        }
    };
    std::vector<std::thread> pool;
    for (int t = 1; t < threads; ++t) pool.emplace_back(run, t);
    run(0);
    for (auto& t : pool) t.join();
}

// A volume held as separate chunks. Chunks that are missing read as zero.
struct ChunkedVolume {
    int64_t chunk_z, chunk_y, chunk_x;         // size of one chunk
    int64_t first_layer;                       // number of the first layer of chunks that is held
    int64_t count_z, count_y, count_x;         // chunks held along each axis
    bool packed;                               // one bit per voxel, lowest bit first
    std::vector<const uint8_t*> chunks;        // in z, y, x order; null where missing

    const uint8_t* chunk(int64_t k, int64_t j, int64_t i) const {
        if (k < 0 || k >= count_z || j >= count_y || i >= count_x) return nullptr;
        return chunks[(k * count_y + j) * count_x + i];
    }

    uint8_t get(int64_t z, int64_t y, int64_t x) const {
        if (z < 0 || y < 0 || x < 0) return 0;
        const uint8_t* data = chunk(z / chunk_z - first_layer, y / chunk_y, x / chunk_x);
        if (!data) return 0;
        const int64_t row = z % chunk_z * chunk_y + y % chunk_y;
        const int64_t column = x % chunk_x;
        if (packed) return (data[row * (chunk_x >> 3) + (column >> 3)] >> (column & 7)) & 1;
        return data[row * chunk_x + column];
    }

    // Up to 32 voxels of a packed volume from (z, y, x) on, along x, lowest bit first.
    uint32_t row_bits(int64_t z, int64_t y, int64_t x, int count) const {
        const int64_t row_bytes = chunk_x >> 3;
        uint32_t out = 0;
        for (int done = 0; done < count;) {
            const int64_t column = (x + done) % chunk_x;
            const int take = (int)std::min<int64_t>(count - done, chunk_x - column);
            const uint8_t* data =
                chunk(z / chunk_z - first_layer, y / chunk_y, (x + done) / chunk_x);
            if (data) {
                const int64_t first_byte = column >> 3;
                const uint8_t* row = data + (z % chunk_z * chunk_y + y % chunk_y) * row_bytes;
                uint64_t bits = 0;
                std::memcpy(&bits, row + first_byte,
                            (size_t)std::min<int64_t>(8, row_bytes - first_byte));
                bits >>= column & 7;
                out |= (uint32_t)(bits & ((1ull << take) - 1)) << done;
            }
            done += take;
        }
        return out;
    }
};

// Decoded 8-bit chunks found by their number, for sampling a few places of a large volume.
struct ChunkMap {
    std::array<int, 3> size;                              // of one chunk, z y x
    std::unordered_map<int64_t, const uint8_t*> chunks;

    static int64_t key(int64_t k, int64_t j, int64_t i) { return (k << 40) | (j << 20) | i; }

    // Value between the eight voxels around p; missing chunks count as zero.
    float trilinear(const float* p) const {
        if (!(p[0] >= 0 && p[1] >= 0 && p[2] >= 0)) return 0;
        const int base[3] = {(int)p[0], (int)p[1], (int)p[2]};
        const float part[3] = {p[0] - (float)base[0], p[1] - (float)base[1], p[2] - (float)base[2]};
        float sum = 0;
        for (int corner = 0; corner < 8; ++corner) {
            const int up[3] = {corner >> 2 & 1, corner >> 1 & 1, corner & 1};
            const int z = base[0] + up[0];
            const int y = base[1] + up[1];
            const int x = base[2] + up[2];
            const auto found = chunks.find(key(z / size[0], y / size[1], x / size[2]));
            if (found == chunks.end()) continue;
            const int64_t row = (int64_t)(z % size[0]) * size[1] + y % size[1];
            const uint8_t value = found->second[row * size[2] + x % size[2]];
            sum += (up[0] ? part[0] : 1 - part[0]) * (up[1] ? part[1] : 1 - part[1]) *
                   (up[2] ? part[2] : 1 - part[2]) * (float)value;
        }
        return sum;
    }
};

}  // namespace turncount
