"""lane 2d fixture design, shared by the build probe and the proof: the known places and numbers."""

# 20 known places in engine cm (x, y, z, seed), a 5 x 4 grid over the middle of the fixture
TABLE = [(-4000.0 + 2000.0 * i, -3000.0 + 2000.0 * j, 0.0, 100 + 10 * i + j)
         for i in range(5) for j in range(4)]
# a 3 point cluster, offsets around each place
CLUSTER = [(0.0, 0.0, 0.0, 1), (200.0, 0.0, 0.0, 2), (0.0, 200.0, 0.0, 3)]
WEIGHT_RATE = 0.05
KEEP = 0.5
