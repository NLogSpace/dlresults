import complexity
import dl

UPPER_BOUNDS = [("ELI", "TRIVIAL", "Every ELI-TBox is satisfiable."),
                ("ALC", "PSpace", "M. Schmidt-Schauß and G. Smolka.  Attributive concept descriptionswith complements.AI, 48(1):1–26, 1991."),
                ("ALCIO", "ExpTime", "[quelle für ALCIO in ExpTime]")]
LOWER_BOUNDS = [("ALC", "PSpace", "M. Schmidt-Schauß and G. Smolka.  Attributive concept descriptionswith complements.AI, 48(1):1–26, 1991."),
                ("ALCI", "NP", "ausgedacht lol"),
                ("ALCI", "coNP", "auch ausgedacht")]

class UpperBound:
    def __init__(self, dl, complexity, source, implied):
        self.dl = dl
        self.complexity = complexity
        self.source = source
        self.implied = implied

    def __str__(self):
        implied_extra = "This follows from " if self.implied else ""
        return "Concept satisfiability for " + self.dl + " is in " + self.complexity + ". " + implied_extra + self.source

class LowerBound:
    def __init__(self, dl, complexity, source, implied):
        self.dl = dl
        self.complexity = complexity
        self.source = source
        self.implied = implied

    def __str__(self):
        implied_extra = "This follows from " if self.implied else ""
        return "Concept satisfiability for " + self.dl + " is " + self.complexity + "-hard. " + implied_extra + self.source

class Satisfiability:
    def __init__(self):
        self.uppers = []
        for x in UPPER_BOUNDS:
            dlogic, compclass, source = x
            self.uppers.append(UpperBound(dlogic, compclass, source, False))
            for y in dl.DLS.get_dls_below(dlogic):
                self.uppers.append((UpperBound(y, compclass, source, True)))
        self.lowers = []
        for x in LOWER_BOUNDS:
            dlogic, compclass, source = x
            self.lowers.append(LowerBound(dlogic, compclass, source, False))
            for y in dl.DLS.get_dls_above(dlogic):
                self.lowers.append((LowerBound(y, compclass, source, True)))

    def print_all_results(self):
        print("====ALL UPPER BOUNDS====")
        for x in self.uppers:
            print(x)
        print("====ALL LOWER BOUNDS====")
        for x in self.lowers:
            print(x)

    def print_best_results(self):
        print("====ALL BEST RESULTS====")
        for l in dl.DL_NAMES:
            best_upper = self.best_upper_bound(l)
            best_lower = self.best_lower_bound(l)
            if len(best_lower) == 1 and len(best_upper) == 1:
                if best_lower[0].complexity == best_upper[0].complexity:
                    print("Concept satisfiability for " + l + " is " + best_lower[0].complexity + "-complete.")
                else:
                    print("Concept satisfiability for " + l + " is " + best_lower[0].complexity + "-hard and in " + best_upper[0].complexity + ".")
            else:
                if len(best_lower) > 0:
                    for low in best_lower:
                        print("Concept satisfiability for " + l + " is " + low.complexity + "-hard.")
                if len(best_upper) > 0:
                    for up in best_upper:
                        print("Concept satisfiability for " + l + " is in " + up.complexity + ".")

    def best_upper_bound(self, dl):
        all_uppers = []
        for up in self.uppers:
            if up.dl == dl:
                all_uppers.append(up.complexity)
        best_upper = complexity.COMP.get_best_upper(all_uppers)
        return list(filter(lambda x: x.complexity in best_upper and x.dl == dl, self.uppers))

    def best_lower_bound(self, dl):
        all_lowers = []
        for low in self.lowers:
            if low.dl == dl:
                all_lowers.append(low.complexity)
        best_lower = complexity.COMP.get_best_lower(all_lowers)
        return list(filter(lambda x: x.complexity in best_lower and x.dl == dl, self.lowers))
