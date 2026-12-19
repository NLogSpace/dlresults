import poset

QL_NAMES = ["AQ", "ELQ", "ELIQ", "fullCQ", "rootedCQ", "CQ", "UCQ", "linear Datalog", "Datalog"]
QL_INCLUSIONS = [
    ("AQ", "ELQ"),
    ("AQ", "fullCQ"),
    ("fullCQ", "rootedCQ"),
    ("ELQ", "ELIQ"),
    ("ELIQ", "rootedCQ"),
    ("rootedCQ", "CQ"),
    ("CQ", "UCQ"),
    ("UCQ", "linear Datalog"),
    ("linear Datalog", "Datalog")]

class QLs:
    def __init__(self):
        self.order = poset.Poset()
        for name in QL_NAMES:
            self.order.add_vertex(name)
        for x in QL_INCLUSIONS:
            ql1, ql2 = x
            self.order.add_edge(ql1, ql2)

    def print_inclusions(self):
        for (a, b) in self.order.edges:
            print(a + " is contained in " + b)

    def get_qls_below(self, x):
        return self.order.get_vertices_below(x)

    def get_qls_above(self, x):
        return self.order.get_vertices_above(x)

QLS = QLs()