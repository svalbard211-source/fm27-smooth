"""Mesh simplification by edge collapse onto existing vertices.

Vertices never move and are never added: only the triangle list gets shorter, so shape,
bones and texture coordinates stay those of the original model.
"""
import heapq
import struct

_SIZES = {0: 4, 1: 2, 2: 1, 10: 4}
_CODES = {0: "f", 1: "e", 2: "b", 10: "I"}
POSITION, UV, BONE_WEIGHTS, BONE_INDICES = 0, 4, 12, 13


def vertex_reader(data, fields, stream_at=None):
    """read(channel, vertex) for a Unity mesh; stream_at is where external vertex data starts."""
    count = fields["m_VertexData.m_VertexCount"][1]
    channels = [tuple(fields["m_VertexData.m_Channels[%d].data.%s" % (i, k)][1]
                      for k in ("stream", "offset", "format", "dimension")) for i in range(14)]
    strides = [0, 0, 0, 0]
    for stream, offset, fmt, dim in channels:
        if dim & 15:
            strides[stream] = max(strides[stream], offset + _SIZES[fmt] * (dim & 15))
    strides = [s + 3 & ~3 for s in strides]
    base = fields["m_VertexData.m_DataSize.length"][0] + 4 if stream_at is None else stream_at
    starts, o = [], base
    for s in strides:
        starts.append(o)
        o = base + ((o - base + s * count) + 15 & ~15)

    def read(channel, i):
        stream, offset, fmt, dim = channels[channel]
        dim &= 15
        if not dim:
            return ()
        return struct.unpack_from("<%d%s" % (dim, _CODES[fmt]), data, starts[stream] + strides[stream] * i + offset)
    return read


def _cross(a, b, c):
    u = [b[i] - a[i] for i in range(3)]
    w = [c[i] - a[i] for i in range(3)]
    return (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])


def simplify(triangles, position, uv, bones, target, bone_weight=0.6, uv_weight=0.02):
    """Return about `target` triangles, as lists of original vertex indices."""
    group, first = {}, {}  # vertices at the same place form one group
    for i in {i for t in triangles for i in t}:
        group[i] = first.setdefault(tuple(round(x, 5) for x in position(i)), i)
    members = {}
    for i, g in group.items():
        members.setdefault(g, []).append(i)
    P = {g: position(g) for g in members}
    T = {k: list(t) for k, t in enumerate(triangles) if len({group[i] for i in t}) == 3}
    faces = {g: set() for g in members}
    for k, t in T.items():
        for i in t:
            faces[group[i]].add(k)

    Q = {g: [0.0] * 10 for g in members}  # quadric error of each group

    def add_plane(g, n, d, w):
        a, b, c = n
        for i, x in enumerate((a * a, a * b, a * c, a * d, b * b, b * c, b * d, c * c, c * d, d * d)):
            Q[g][i] += w * x

    edges = {}
    for t in T.values():
        g = [group[i] for i in t]
        n = _cross(*(P[x] for x in g))
        size = sum(x * x for x in n) ** .5
        if size < 1e-12:
            continue
        n = [x / size for x in n]
        for x in g:
            add_plane(x, n, -sum(n[i] * P[g[0]][i] for i in range(3)), size)
        for x, y in ((0, 1), (1, 2), (2, 0)):
            edges.setdefault(frozenset((g[x], g[y])), []).append(n)
    for e, normals in edges.items():  # keep open borders in place
        if len(normals) == 1 and len(e) == 2:
            x, y = e
            m = _cross((0, 0, 0), [P[y][i] - P[x][i] for i in range(3)], normals[0])
            size = sum(i * i for i in m) ** .5 or 1
            m = [i / size for i in m]
            for g in e:
                add_plane(g, m, -sum(m[i] * P[x][i] for i in range(3)), size * size)

    def nearest(i, v):
        return min(members[v], key=lambda j: sum((p - r) ** 2 for p, r in zip(uv(i), uv(j))))

    def cost(u, v):
        x, y, z = P[v]
        q = [Q[u][i] + Q[v][i] for i in range(10)]
        e = (q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y
             + 2 * q[5] * y * z + 2 * q[6] * y + q[7] * z * z + 2 * q[8] * z + q[9])
        d2 = sum((P[u][i] - P[v][i]) ** 2 for i in range(3))
        a, b = bones(u), bones(v)
        bone = sum((a.get(k, 0) - b.get(k, 0)) ** 2 for k in a.keys() | b.keys())
        tex = max(min(sum((p - r) ** 2 for p, r in zip(uv(i), uv(j))) for j in members[v]) for i in members[u])
        return max(e, 0) + d2 * d2 * .05 + d2 * d2 * bone_weight * bone + d2 * uv_weight * min(tex, .25)

    age = dict.fromkeys(members, 0)
    heap = []

    def push(u, v):
        heapq.heappush(heap, (cost(u, v), u, v, age[u], age[v]))
    for e in edges:
        if len(e) == 2:
            u, v = e
            push(u, v)
            push(v, u)
    while len(T) > target and heap:
        _, u, v, age_u, age_v = heapq.heappop(heap)
        if u not in faces or v not in faces or age[u] != age_u or age[v] != age_v:
            continue
        flips = False
        for k in faces[u]:
            g = [group[i] for i in T[k]]
            if v in g:
                continue
            a = _cross(*(P[x] for x in g))
            d = _cross(*(P[v if x == u else x] for x in g))
            if sum(p * q for p, q in zip(a, d)) < .15 * (sum(p * p for p in a) * sum(q * q for q in d)) ** .5:
                flips = True
                break
        if flips:
            continue
        moved = {i: nearest(i, v) for i in members[u]}
        for k in list(faces[u]):
            t = T[k]
            if v in [group[i] for i in t]:
                for i in t:
                    faces[group[i]].discard(k)
                del T[k]
            else:
                T[k] = [moved.get(i, i) for i in t]
                faces[v].add(k)
        for i in range(10):
            Q[v][i] += Q[u][i]
        del faces[u]
        age[v] += 1
        for w in {group[i] for k in faces[v] for i in T[k]} - {v}:
            push(v, w)
            push(w, v)
    return list(T.values())
