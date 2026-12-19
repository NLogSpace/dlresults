from problem import Problem

def read_results_from_file(filename):
    f = open(filename, "r")
    first_line = f.readline()
    array = first_line.split("|")
    problem_name = array[0]
    file_problem_params = array[1]
    problem_description = array[2]
    list_params = file_problem_params.split(",")
    num_params = len(list_params) // 2
    params = []
    for i in range(num_params):
        params.append((list_params[2*i], list_params[2*i+1] == "True"))
    problem = Problem(problem_name, problem_description, params)

    results = f.readlines()
    for line in results:
        result = line.split("|")
        params = result[0].split(",")
        complexity = result[-2]
        source = result[-1]
        if source.endswith("\n"):
            source = source[:-1]
        if complexity.endswith("-hard"):
            problem.add_lower_bound(params, complexity[:-5], source)
        if complexity.endswith("-complete"):
            problem.add_completeness_result(params, complexity[:-9], source)
        if complexity == "trivial" or complexity == "decidable":
            problem.add_upper_bound(params, complexity, source)
        if complexity.startswith("in "):
            problem.add_upper_bound(params, complexity[3:], source)
        if complexity == "undecidable":
            problem.add_lower_bound(params, complexity, source)

    return problem


def write_html_into_file(problem, filename):
    file = open("html/" + filename, "w")
    file.write(problem.html_export())

sati = read_results_from_file("tboxsat.txt")
write_html_into_file(sati, "tboxsat.html")

qbe = read_results_from_file("qbe.txt")
write_html_into_file(qbe, "qbe.html")

qbesig = read_results_from_file("qbe-sig.txt")
write_html_into_file(qbesig, "qbe-sig.html")