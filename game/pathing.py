"""Tile pathfinding on the walkable grid.

A* with a Manhattan heuristic, four-connected so villagers do not cut diagonally
through the corner of a building. Paths are cached by (start, goal) because a
villager's patrol repeats the same legs all day and the terrain never changes.
"""
import heapq

NEIGHBOURS = ((1, 0), (-1, 0), (0, 1), (0, -1))


class Pathfinder(object):
    def __init__(self, scene):
        self.scene = scene
        self._cache = {}
        self.misses = 0

    def path(self, start, goal):
        """List of tiles from start to goal inclusive, or [] if unreachable."""
        key = (start, goal)
        hit = self._cache.get(key)
        if hit is not None:
            return hit
        out = self._astar(start, goal)
        self._cache[key] = out
        if not out:
            self.misses += 1
        return out

    def _astar(self, start, goal):
        s = self.scene
        if start == goal:
            return [start]
        if s.blocked(*goal) or s.blocked(*start):
            return []
        openq = [(0, start)]
        came = {start: None}
        g = {start: 0}
        gx, gy = goal
        limit = 60 * 60 * 4
        seen = 0
        while openq:
            _, cur = heapq.heappop(openq)
            if cur == goal:
                break
            seen += 1
            if seen > limit:
                return []
            cx, cy = cur
            for dx, dy in NEIGHBOURS:
                nx, ny = cx + dx, cy + dy
                if s.blocked(nx, ny):
                    continue
                ng = g[cur] + 1
                nxt = (nx, ny)
                if ng < g.get(nxt, 1 << 30):
                    g[nxt] = ng
                    came[nxt] = cur
                    h = abs(nx - gx) + abs(ny - gy)
                    heapq.heappush(openq, (ng + h, nxt))
        if goal not in came:
            return []
        out = []
        n = goal
        while n is not None:
            out.append(n)
            n = came[n]
        out.reverse()
        return out

    def nearest_walkable(self, x, y, limit=8):
        if not self.scene.blocked(x, y):
            return (x, y)
        for rad in range(1, limit + 1):
            best = None
            for dy in range(-rad, rad + 1):
                for dx in range(-rad, rad + 1):
                    if max(abs(dx), abs(dy)) != rad:
                        continue
                    nx, ny = x + dx, y + dy
                    if not self.scene.blocked(nx, ny):
                        d = dx * dx + dy * dy
                        if best is None or d < best[0]:
                            best = (d, (nx, ny))
            if best:
                return best[1]
        return (x, y)
