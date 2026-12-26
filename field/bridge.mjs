// Calls the functions of a package of npm: one line of JSON in, one line of JSON out.
import { createInterface } from 'node:readline'

const name = process.argv[2]
const from = { '@statlab/core': ['/methods/survival', '/methods/multivariate'], 'kaplan-meier': ['/dist/index.js'] }[name] ?? ['']
const got = Object.assign({}, ...(await Promise.all(from.map((path) => import(name + path)))))
const lib = { ...(got.default ?? {}), ...got }
const subjects = (time, event, group) => time.map((t, i) => ({ time: t, event: event[i] === 1, ...(group && { group: String(group[i]) }) }))
const arms = (time, event, group) => [...new Set(group)].sort().map((g) => subjects(time, event).filter((_, i) => group[i] === g))
const log = (tables) => tables.map(([[a, b], [c, d]]) => [a, b, c, d])

const packages = {
  '@numero-uno-jpn/rstats': {
    kaplan_meier: (t, e) => { const r = lib.survfit(t, e); return { time: r.time, survival: r.surv, std_err: r.stdErr } },
    logrank_test: (t, e, g) => { const r = lib.survdiff(t, e, g); return { statistic: r.chisq, p_value: r.pvalue } },
    cox_regression: (t, e, X) => { const r = lib.coxph(t, e, X); return { coef: r.coefficients, std_err: r.var.map((v, i) => Math.sqrt(v[i])) } },
    icc_agreement: (x) => { const r = lib.ICC(x, { lmer: false }).results; const of = (k) => r.find((q) => q.type === k).ICC; return { single: of('ICC2'), average: of('ICC2k') } },
    random_effects: (y, v) => { const r = lib.rma(y, v, { method: 'DL' }); return { mean: Object.entries(r.beta).filter(([k]) => k !== 'dim').map(([, v]) => v).flat(3).filter((v) => typeof v === 'number')[0], raw: r.beta, std_err: [r.se].flat()[0], tau2: r.tau2 } },
    benjamini_hochberg: (p) => ({ adjusted: lib.pAdjust(p, { method: 'BH' }) }),
    mantel_haenszel: (T) => { const s = log(T); const col = (k) => s.map((q) => q[k]); const r = lib.rmaMh({ ai: col(0), bi: col(1), ci: col(2), di: col(3), measure: 'OR' }); return { odds_ratio: Math.exp(r.beta), log_std_err: r.se } },
  },
  '@statlab/core': {
    logrank_test: (t, e, g) => { const a = arms(t, e, g).map((s) => s.map((o) => ({ ...o, event: +o.event }))); const r = lib.logRankTest(...a); return { statistic: r.chi2, p_value: r.p } },
    cox_regression: (t, e, X) => { const names = X[0].map((_, j) => 'x' + j); const r = lib.coxPH(X.map((row, i) => ({ time: t[i], event: e[i], ...Object.fromEntries(row.map((v, j) => ['x' + j, v])) })), names).coefficients; return { coef: r.map((q) => q.beta), std_err: r.map((q) => q.se) } },
    icc_agreement: (x) => { const r = lib.icc(x); return { single: r.icc21, raw: r } },
    random_effects: (y, v) => { const r = lib.metaAnalysis(y.map((d, i) => ({ d, se: Math.sqrt(v[i]) }))); return { mean: r.dRE, std_err: r.seRE, tau2: r.tau2 } },
  },
  statcore: {
    kaplan_meier: (t, e) => { const p = lib.kaplanMeier(subjects(t, e)).points; return { time: p.map((q) => q.time), survival: p.map((q) => q.survival), std_err: p.map((q) => q.se) } },
    logrank_test: (t, e, g) => { const r = lib.logRank(subjects(t, e, g)); return { statistic: r.chiSquare, p_value: r.pValue } },
    benjamini_hochberg: (p) => ({ adjusted: lib.bhAdjust(p) }),
  },
  'klar-charts': {
    kaplan_meier: (t, e) => { const p = lib.kaplanMeier(subjects(t, e)).steps; return { time: p.map((q) => q.t), survival: p.map((q) => q.s) } },
    logrank_test: (t, e, g) => { const r = lib.logRank(arms(t, e, g)); return { statistic: r.chi2, p_value: r.p } },
    benjamini_hochberg: (p) => ({ adjusted: lib.bhAdjust(p) }),
    random_effects: (y, v) => { const z = 1.959963984540054; const r = lib.metaAnalysis(y.map((d, i) => ({ label: 's' + i, estimate: d, lo: d - z * Math.sqrt(v[i]), hi: d + z * Math.sqrt(v[i]) })), false, 'random'); return { mean: r.estimate, tau2: r.tau2, raw: r } },
  },
  '@mark1russell7/rigor-statistics': {
    kaplan_meier: (t, e) => { const p = lib.kaplanMeier(t.map((q, i) => ({ time: q, censored: e[i] !== 1 }))).steps; return { time: p.map((q) => q.time), survival: p.map((q) => q.chance), std_err: p.map((q) => q.se) } },
  },
  '@fullstax/kaplan-meier-estimator': {
    kaplan_meier: (t, e) => { const p = lib.compute(t, e.map((x) => x === 1)); return { raw: p, time: p.map((q) => q.time), survival: p.map((q) => q.rate) } },
  },
  'kaplan-meier': {
    kaplan_meier: (t, e) => { const p = lib.compute(t, e); return { time: p.map((q) => q.t), survival: p.map((q) => q.s) } },
    logrank_test: (t, e, g) => { const a = arms(t, e, g).map((s) => ({ tte: s.map((o) => o.time), ev: s.map((o) => o.event) })); const r = lib.logranktest(a); return { statistic: r.KMStats, p_value: r.pValue } },
  },
  '@tpmjs/tools-multiple-testing-adjust': {
    benjamini_hochberg: async (p) => { const r = await lib.multipleTestingAdjustTool.execute({ pValues: p, method: 'bh' }); return { adjusted: r.adjustedPValues ?? r.adjusted, raw: r } },
  },
  'dsh-meta-analysis': {
    random_effects: (y, v) => { const r = lib.pool(y.map((d, i) => ({ label: 's' + i, effect: d, se: Math.sqrt(v[i]) })), { model: 'random' }); return { mean: r.random.effect, std_err: r.random.se, tau2: r.tau2, raw: r.random } },
  },
  '@danielsimonjr/mathts-statistics': {
    logrank_test: (t, e, g) => { const a = arms(t, e, g).map((s) => ({ uncensored: s.filter((o) => o.event).map((o) => o.time), right: s.filter((o) => !o.event).map((o) => o.time) })); const r = lib.logrank(...a); return { statistic: r.statistic ** 2, p_value: r.pValue } },
    cox_regression: (t, e, X) => { const r = lib.coxphfit(X, t, { event: e, ties: 'efron' }); return { coef: r.beta, std_err: r.stats.se } },
  },
  '@stdlib/stats-padjust': { benjamini_hochberg: (p) => ({ adjusted: got.default(p, 'bh') }) },
}

for await (const line of createInterface({ input: process.stdin })) {
  const { method, args } = JSON.parse(line)
  let out
  try { out = await packages[name][method](...args) } catch (e) { out = { failed: String(e?.stack ?? e).slice(0, 300) } }
  process.stdout.write(JSON.stringify(out) + '\n')
}
