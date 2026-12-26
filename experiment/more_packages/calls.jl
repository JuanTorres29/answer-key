# Calls packages of Julia as their users would: julia calls.jl inputs.json outputs.jsonl
import Pkg
Pkg.add(["JSON", "Survival", "MultipleTesting", "FixedEffectModels", "DataFrames"])
using JSON, Survival, MultipleTesting, FixedEffectModels, DataFrames

matrix(rows) = permutedims(reduce(hcat, [Float64.(row) for row in rows]))
events(a) = EventTime.(Float64.(a["time"]), a["event"] .== 1)
codes(groups) = Int.(indexin(groups, unique(groups)))
line(a) = DataFrame(y = Float64.(a["y"]), x = matrix(a["X"])[:, 2])
fitted(m) = Dict("coef" => coef(m), "std_err" => stderror(m))
version(name) = string(only(d.version for d in values(Pkg.dependencies()) if d.name == name))

function curve(a)
    k = fit(KaplanMeier, events(a))
    Dict("time" => k.events.time, "survival" => k.survival, "std_err" => k.stderr .* k.survival)
end
function clustered(a)
    d = line(a)
    d.g = codes(a["cluster"])
    fitted(reg(d, @formula(y ~ x), Vcov.cluster(:g)))
end
function clustered_twice(a)
    d = line(a)
    d.g, d.h = codes(a["first"]), codes(a["second"])
    fitted(reg(d, @formula(y ~ x), Vcov.cluster(:g, :h)))
end

calls = [
    ("Survival", "kaplan_meier", curve),
    ("Survival", "cox_regression", a -> fitted(fit(CoxModel, matrix(a["X"]), events(a)))),
    ("MultipleTesting", "benjamini_hochberg", a -> Dict("adjusted" => adjust(Float64.(a["p_values"]), BenjaminiHochberg()))),
    ("FixedEffectModels", "ols_cluster", clustered),
    ("FixedEffectModels", "ols_two_way_cluster", clustered_twice),
]
inputs = JSON.parsefile(ARGS[1])
open(ARGS[2], "w") do io
    for (name, method, call) in calls
        out = map(inputs[method]) do a
            try
                Dict(key => [isfinite(x) ? x : nothing for x in value] for (key, value) in call(a))
            catch error
                Dict("failed" => first(sprint(showerror, error), 300))
            end
        end
        row = Dict("language" => "Julia", "package" => name, "method" => method, "version" => version(name), "out" => out)
        println(io, JSON.json(row))
    end
end
