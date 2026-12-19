import itertools

import complexity
import dl
import ql

class Problem:
    def __init__(self, name, description, params):
        self.name = name
        self.description = description
        self.params = params
        self.num_params = len(params)
        self.upper_bounds = []
        self.lower_bounds = []

    def add_lower_bound(self, pars, comp, source):
        self.check_params_for_consistency(pars, comp)
        if (pars, comp, source) not in self.lower_bounds:
            self.lower_bounds.append((pars, comp, source))
        for element in self.get_all_parameter_combinations():
            can_be_transferred = True
            for i in range(self.num_params):
                if self.params[i][1] == False and element[i] != pars[i]:
                    can_be_transferred = False
                if self.params[i][1] == True:
                    if self.params[i][0] == "DL":
                        if not (pars[i], element[i]) in dl.DLS.order.edges:
                            can_be_transferred = False
                    elif self.params[i][0] == "QL":
                        if not (pars[i], element[i]) in ql.QLS.order.edges:
                            can_be_transferred = False
            if can_be_transferred:
                if (list(element), comp, source) not in self.lower_bounds:
                    self.lower_bounds.append((list(element), comp, source))

    def add_upper_bound(self, pars, comp, source):
        self.check_params_for_consistency(pars, comp)
        self.upper_bounds.append((pars, comp, source))
        for element in self.get_all_parameter_combinations():
            can_be_transferred = True
            for i in range(self.num_params):
                if self.params[i][1] == False and element[i] != pars[i]:
                    can_be_transferred = False
                if self.params[i][1] == True:
                    if self.params[i][0] == "DL":
                        if not (element[i], pars[i]) in dl.DLS.order.edges:
                            can_be_transferred = False
                    elif self.params[i][0] == "QL":
                        if not (element[i], pars[i]) in ql.QLS.order.edges:
                            can_be_transferred = False
            if can_be_transferred:
                if (list(element), comp, source) not in self.upper_bounds:
                    self.upper_bounds.append((list(element), comp, source))

    def get_all_parameter_combinations(self):
        param_lists = []
        for i in range(self.num_params):
            if self.params[i][0] == "DL":
                param_lists.append(dl.DL_NAMES)
            elif self.params[i][0] == "QL":
                param_lists.append((ql.QL_NAMES))
            else:
                raise ValueError("Wrong parameter name.")
        return itertools.product(*param_lists)

    def add_completeness_result(self, pars, comp, source):
        self.add_lower_bound(pars, comp, source)
        self.add_upper_bound(pars, comp, source)

    def check_params_for_consistency(self, pars, comp):
        if len(pars) != self.num_params:
            raise ValueError('The number of parameters is wrong.')
        for i in range(len(pars)):
            if self.params[i][0] == "DL" and pars[i] not in dl.DL_NAMES:
                raise ValueError('Expected a DL name.')
            elif self.params[i][0] == "QL" and pars[i] not in ql.QL_NAMES:
                raise ValueError('Expected a query language.')
        if comp not in complexity.COMPLEXITY_NAMES:
            raise ValueError('Expected a complexity class.')

    def best_upper_bound(self, params):
        all_uppers = []
        for up in self.upper_bounds:
            if up[0] == params:
                all_uppers.append(up[1])
        best_upper = complexity.COMP.get_best_upper(all_uppers)
        return list(filter(lambda x: x[1] in best_upper and x[0] == params, self.upper_bounds))

    def best_lower_bound(self, params):
        all_lowers = []
        for low in self.lower_bounds:
            if low[0] == params:
                all_lowers.append(low[1])
        best_lower = complexity.COMP.get_best_lower(all_lowers)
        return list(filter(lambda x: x[1] in best_lower and x[0] == params, self.lower_bounds))

    def print_all_lower_bounds(self):
        print("==== LOWER BOUNDS ====")
        for x in self.lower_bounds:
            print(x)

    def print_all_upper_bounds(self):
        print("==== UPPER BOUNDS ====")
        for x in self.upper_bounds:
            print(x)

    def formulate_best_result_for_params(self, params):
        s = ""
        best_lower = self.best_lower_bound(params)
        best_upper = self.best_upper_bound(params)

        best_lower = map(lambda x: x[1], best_lower)
        best_upper = map(lambda x: x[1], best_upper)

        s = complexity.COMP.formulate_result(best_upper, best_lower)

        return s

    def html_export(self):
        html = "<html><head><link rel=\"stylesheet\" href=\"style.css\"></head>"
        html += "<h1>" + self.name + "</h1>"
        html += "<p>" + self.description + "</p>"
        html += "<table border=1>"
        if self.num_params == 1:
            html += "<tr><th>" + self.params[0][0] + "</th><th>Complexity</th></tr>"
            if self.params[0][0] == "DL":
                params = dl.DL_NAMES
            if self.params[0][0] == "QL":
                params = ql.QL_NAMES
            for i in range(len(params)):
                html += "<tr><th>" + dl.DL_NAMES[i] + "</th>"
                html += "<td>" + self.formulate_best_result_for_params([params[i]]) + "</td></tr>"
        if self.num_params == 2:
            if self.params[0][0] == "DL":
                row_params = dl.DL_NAMES
            if self.params[0][0] == "QL":
                row_params = ql.QL_NAMES
            if self.params[1][0] == "DL":
                col_params = dl.DL_NAMES
            if self.params[1][0] == "QL":
                col_params = ql.QL_NAMES
            # first row
            html += "<tr><th></th>"
            for j in range(len(col_params)):
                html += "<th>" + col_params[j] + "</th>"
            html += "</tr>"
            for i in range(len(row_params)):
                html += "<tr><th>" + row_params[i] + "</th>"
                for j in range(len(col_params)):
                    html += "<td>" + self.formulate_best_result_for_params([row_params[i], col_params[j]]) + "</td>"
                html += "</tr>"
        html += "</table></html>"
        return html
