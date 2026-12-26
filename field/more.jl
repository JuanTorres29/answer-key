# What four packages of Julia give on the same inputs: julia field/more.jl inputs.json outputs.json
import Pkg
Pkg.add(["JSON", "Survival", "MultipleTesting", "FixedEffectModels", "DataFrames"])
using JSON, Survival, MultipleTesting, FixedEffectModels, DataFrames
inputs = JSON.parsefile(ARGS[1])
matrix(rows) = permutedims(reduce(hcat, [Float64.(r) for r in rows]))
version(name) = string(first(d.version for d in values(Pkg.dependencies()) if d.name == name))
events(a) = EventTime.(Float64.(a["time"]), a["event"] .== 1)
line(a) = DataFrame(y = Float64.(a["y"]), x = matrix(a["X"])[:, 2])
both(m) = Dict("coef" => coef(m), "std_err" => stderror(m))

calls = [
    ("Survival", "kaplan_meier", a -> (k = fit(KaplanMeier, events(a)); Dict("time" => k.events.time, "survival" => k.survival, "std_err" => k.stderr .* k.survival))),
    ("Survival", "cox_regression", a -> both(fit(CoxModel, matrix(a["X"]), events(a)))),
    ("MultipleTesting", "benjamini_hochberg", a -> Dict("adjusted" => adjust(Float64.(a["p"]), BenjaminiHochberg()))),
    ("FixedEffectModels", "ols_cluster", a -> (d = line(a); d.g = Int.(indexin(a["cluster"], unique(a["cluster"]))); both(reg(d, @formula(y ~ x), Vcov.cluster(:g))))),
    ("FixedEffectModels", "ols_two_way_cluster", a -> (d = line(a); d.g = Int.(a["first"]); d.h = Int.(a["second"]); both(reg(d, @formula(y ~ x), Vcov.cluster(:g, :h))))),
]
out = map(calls) do (name, method, f)
    got = map(inputs[method]) do a
        try
            r = f(a)
            Dict(k => [isfinite(x) ? x : nothing for x in v] for (k, v) in r)
        catch e
            Dict("failed" => first(sprint(showerror, e), 200))
        end
    end
    Dict("package" => "julia:" * name, "version" => version(name), "method" => method, "out" => got)
end
open(io -> JSON.print(io, out), ARGS[2], "w")
