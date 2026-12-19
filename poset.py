class Poset:
    def __init__(self):
        self.vertices = []
        self.edges = []

    def add_vertex(self, vert):
        self.vertices.append(vert)

    def add_edge(self, v1, v2):
        self.edges.append((v1, v2))
        self.transitive_closure()

    def transitive_closure(self):
        changed = True
        while changed:
            changed = False
            for e1 in self.edges:
                for e2 in self.edges:
                    v1, v2 = e1
                    v3, v4 = e2
                    if v2 == v3:
                        if (v1, v4) not in self.edges:
                            self.edges.append((v1, v4))
                            changed = True

    def get_vertices_below(self, v):
        result = []
        for e in self.edges:
            v1, v2 = e
            if v == v2:
                result.append(v1)
        return result

    def get_vertices_above(self, v):
        result = []
        for e in self.edges:
            v1, v2 = e
            if v == v1:
                result.append(v2)
        return result

    def get_maximal_vertices_below(self, v):
        result = self.get_vertices_below()
        return self.get_maxima(result)

    def get_minimal_vertices_above(self, v):
        result = self.get_vertices_above()
        return self.get_minima(result)

    def get_minima(self, list):
        to_remove = []
        for v in list:
            for e in self.edges:
                v1, v2 = e
                if v1 in list and v == v2:
                    to_remove.append(v)
        return [v for v in list if v not in to_remove]

    def get_maxima(self, list):
        to_remove = []
        for v in list:
            for e in self.edges:
                v1, v2 = e
                if v == v1 and v2 in list:
                    to_remove.append(v)
        return [v for v in list if v not in to_remove]
