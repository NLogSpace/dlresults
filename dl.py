import poset

DL_NAMES = ["without ontology", "EL", "ELI", "ELH", "ELHI", "Horn-ALC", "Horn-ALCI", "ALC", "ALCI", "ALCIO", "ALCOIF", "ALCOIQ"]
DL_INCLUSIONS = [
    ("without ontology", "EL"),
    ("EL", "ELI"),
    ("EL", "ELH"),
    ("ELI", "ELHI"),
    ("EL", "Horn-ALC"),
    ("ELI", "Horn-ALCI"),
    ("Horn-ALC", "Horn-ALCI"),
    ("Horn-ALC", "ALC"),
    ("Horn-ALCI", "ALCI"),
    ("ALC", "ALCI"),
    ("ALCI", "ALCIO"),
    ("ALCIO", "ALCOIF"),
    ("ALCOIF", "ALCOIQ")]

class DLs:
    def __init__(self):
        self.order = poset.Poset()
        for name in DL_NAMES:
            self.order.add_vertex(name)
        for x in DL_INCLUSIONS:
            dl1, dl2 = x
            self.order.add_edge(dl1, dl2)

    def print_inclusions(self):
        for (a, b) in self.order.edges:
            print(a + " is contained in " + b)

    def get_dls_below(self, x):
        return self.order.get_vertices_below(x)

    def get_dls_above(self, x):
        return self.order.get_vertices_above(x)

DLS = DLs()