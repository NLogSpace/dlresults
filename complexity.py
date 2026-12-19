import poset

COMPLEXITY_NAMES = ["trivial", "AC0", "LogSpace", "NL", "P", "NP", "coNP", "PSpace", "ExpTime", "NExpTime", "coNExpTime", "ExpSpace", "2ExpTime", "decidable", "undecidable"]
COMPLEXITY_INCLUSIONS = [
    ("trivial", "AC0"),
    ("AC0", "LogSpace"),
    ("LogSpace", "NL"),
    ("NL", "P"),
    ("P", "NP"),
    ("P", "coNP"),
    ("NP", "PSpace"),
    ("coNP", "PSpace"),
    ("PSpace", "ExpTime"),
    ("ExpTime", "NExpTime"),
    ("ExpTime", "coNExpTime"),
    ("NExpTime", "ExpSpace"),
    ("coNExpTime", "ExpSpace"),
    ("ExpSpace", "2ExpTime"),
    ("2ExpTime", "decidable"),
    ("decidable", "undecidable")]

class Complexity:
    def __init__(self):
        self.order = poset.Poset()
        for name in COMPLEXITY_NAMES:
            self.order.add_vertex(name)
        for x in COMPLEXITY_INCLUSIONS:
            cc1, cc2 = x
            self.order.add_edge(cc1, cc2)

    def get_dls_below(self, x):
        return self.order.get_vertices_below(x)

    def get_dls_above(self, x):
        return self.order.get_vertices_above(x)

    def get_best_upper(self, uppers):
        return self.order.get_minima(uppers)

    def get_best_lower(self, lowers):
        return self.order.get_maxima(lowers)

    """upper_bounds and lower_bounds are lists of complexity classes.
     the result is the best summary of these results"""

    def formulate_result(self, upper_bounds, lower_bounds):
        list_of_strings = []

        # remove duplicates
        upper_bounds = list(dict.fromkeys(upper_bounds))
        lower_bounds = list(dict.fromkeys(lower_bounds))

        if len(lower_bounds) == 1 and len(upper_bounds) == 1:
            if lower_bounds[0] == upper_bounds[0]:
                return lower_bounds[0] + "-complete"

        if len(lower_bounds) > 0:
            for low in lower_bounds:
                if low == "undecidable":
                    list_of_strings.append("undecidable")
                else:
                    list_of_strings.append(low + "-hard")
        if len(upper_bounds) > 0:
            for up in upper_bounds:
                if up == "decidable":
                    list_of_strings.append("decidable")
                else:
                    list_of_strings.append("in " + up)
        if len(list_of_strings) == 0:
            return ""
        if len(list_of_strings) == 1:
            return list_of_strings[0]
        else:
            return ", ".join(list_of_strings[:-1]) + " and " + list_of_strings[-1]

COMP = Complexity()
