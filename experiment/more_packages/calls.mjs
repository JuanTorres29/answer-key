// Calls packages of npm as their users would: see run.sh.
//
//     node calls.mjs --list                       the packages
//     node calls.mjs @statlab/core inputs.json    a line of JSON for each of its methods
import { readFileSync } from 'node:fs'

const z = 1.959963984540054
const subjects = (time, event) => time.map((t, i) => ({ time: t, event: event[i] === 1 }))
const grouped = (time, event, group) => subjects(time, event).map((one, i) => ({ ...one, group: group[i] }))
const arms = (time, event, group) =>
  [...new Set(group)].sort().map((name) => subjects(time, event).filter((_, i) => group[i] === name))
const study = (estimate, variance, one) => estimate.map((d, i) => one(d, Math.sqrt(variance[i]), `study ${i}`))
const cells = (tables) => tables.map(([[a, b], [c, d]]) => [a, b, c, d])
const steps = (points, time, survival, error) => ({
  time: points.map((p) => p[time]),
  survival: points.map((p) => p[survival]),
  ...(error && { std_err: points.map((p) => p[error]) }),
})

const calls = {
  '@numero-uno-jpn/rstats': (lib) => ({
    kaplan_meier: (t, e) => { const got = lib.survfit(t, e); return { time: got.time, survival: got.surv, std_err: got.stdErr } },
    logrank_test: (t, e, g) => { const got = lib.survdiff(t, e, g); return { statistic: got.chisq, p_value: got.pvalue } },
    cox_regression: (t, e, X) => { const got = lib.coxph(t, e, X); return { coef: got.coefficients, std_err: got.var.map((row, i) => Math.sqrt(row[i])) } },
    icc_agreement: (x) => {
      const got = Object.fromEntries(lib.ICC(x, { lmer: false }).results.map((one) => [one.type, one.ICC]))
      return { single: got.ICC2, average: got.ICC2k }
    },
    random_effects: (y, v) => { const got = lib.rma(y, v, { method: 'DL' }); return { mean: got.beta.rows[0][0], std_err: [got.se].flat()[0], tau2: got.tau2 } },
    mantel_haenszel: (tables) => {
      const [ai, bi, ci, di] = [0, 1, 2, 3].map((k) => cells(tables).map((one) => one[k]))
      const got = lib.rmaMh({ ai, bi, ci, di, measure: 'OR' })
      return { odds_ratio: Math.exp(got.beta), log_std_err: got.se }
    },
    benjamini_hochberg: (p) => ({ adjusted: lib.pAdjust(p, { method: 'BH' }) }),
  }),
  '@statlab/core': (lib) => ({
    logrank_test: (t, e, g) => {
      const got = lib.logRankTest(...arms(t, e, g).map((arm) => arm.map((one) => ({ ...one, event: +one.event }))))
      return { statistic: got.chi2, p_value: got.p }
    },
    cox_regression: (t, e, X) => {
      const names = X[0].map((_, j) => `x${j}`)
      const data = X.map((row, i) => ({ time: t[i], event: e[i], ...Object.fromEntries(row.map((value, j) => [names[j], value])) }))
      const got = lib.coxPH(data, names).coefficients
      return { coef: got.map((one) => one.beta), std_err: got.map((one) => one.se) }
    },
    icc_agreement: (x) => { const got = lib.icc(x); return { single: got.icc21, one_way: got.icc11 } },
    random_effects: (y, v) => { const got = lib.metaAnalysis(study(y, v, (d, se) => ({ d, se }))); return { mean: got.dRE, std_err: got.seRE, tau2: got.tau2 } },
  }),
  statcore: (lib) => ({
    kaplan_meier: (t, e) => steps(lib.kaplanMeier(subjects(t, e)).points, 'time', 'survival', 'se'),
    logrank_test: (t, e, g) => { const got = lib.logRank(grouped(t, e, g)); return { statistic: got.chiSquare, p_value: got.pValue } },
    benjamini_hochberg: (p) => ({ adjusted: lib.bhAdjust(p) }),
  }),
  'klar-charts': (lib) => ({
    kaplan_meier: (t, e) => steps(lib.kaplanMeier(subjects(t, e)).steps, 't', 's'),
    logrank_test: (t, e, g) => { const got = lib.logRank(arms(t, e, g)); return { statistic: got.chi2, p_value: got.p } },
    random_effects: (y, v) => ({ mean: lib.metaAnalysis(study(y, v, (d, se, label) => ({ label, estimate: d, lo: d - z * se, hi: d + z * se })), false, 'random').estimate }),
    benjamini_hochberg: (p) => ({ adjusted: lib.bhAdjust(p) }),
  }),
  '@mark1russell7/rigor-statistics': (lib) => ({
    kaplan_meier: (t, e) => steps(lib.kaplanMeier(t.map((time, i) => ({ time, censored: e[i] !== 1 }))).steps, 'time', 'chance', 'se'),
  }),
  '@fullstax/kaplan-meier-estimator': (lib) => ({
    kaplan_meier: (t, e) => steps(lib.compute(t, e.map((one) => one === 1)), 'time', 'rate'),
  }),
  '@tpmjs/tools-multiple-testing-adjust': (lib) => ({
    benjamini_hochberg: async (p) => ({ adjusted: (await lib.multipleTestingAdjustTool.execute({ pValues: p, method: 'bh' })).adjusted }),
  }),
  'dsh-meta-analysis': (lib) => ({
    random_effects: (y, v) => {
      const got = lib.pool(study(y, v, (effect, se, label) => ({ label, effect, se })), { model: 'random' })
      return { mean: got.random.effect, std_err: got.random.se, tau2: got.tau2 }
    },
  }),
  '@danielsimonjr/mathts-statistics': (lib) => ({
    logrank_test: (t, e, g) => {
      const times = (arm, event) => arm.filter((one) => one.event === event).map((one) => one.time)
      const got = lib.logrank(...arms(t, e, g).map((arm) => ({ uncensored: times(arm, true), right: times(arm, false) })))
      return { statistic: got.statistic ** 2, p_value: got.pValue }
    },
    cox_regression: (t, e, X) => { const got = lib.coxphfit(X, t, { event: e, ties: 'efron' }); return { coef: got.beta, std_err: got.stats.se } },
  }),
  '@stdlib/stats-padjust': (lib) => ({ benjamini_hochberg: (p) => ({ adjusted: lib.default(p, 'bh') }) }),
}

const [name, path] = process.argv.slice(2)
if (name === '--list') {
  console.log(Object.keys(calls).join('\n'))
} else {
  const parts = name === '@statlab/core' ? ['/methods/survival', '/methods/multivariate'] : ['']
  const loaded = await Promise.all(parts.map((part) => import(name + part)))
  const lib = Object.assign({}, ...loaded.map((one) => ({ ...one.default, ...one })))
  const version = JSON.parse(readFileSync(`node_modules/${name}/package.json`, 'utf8')).version
  const inputs = JSON.parse(readFileSync(path, 'utf8'))
  for (const [method, call] of Object.entries(calls[name](lib))) {
    const out = []
    for (const given of inputs[method]) {
      try {
        const got = await call(...Object.values(given))
        out.push(Object.fromEntries(Object.entries(got).map(([key, value]) => [key, [value].flat()])))
      } catch (error) {
        out.push({ failed: String(error).slice(0, 300) })
      }
    }
    console.log(JSON.stringify({ language: 'JavaScript', package: name, method, version, out }))
  }
}
