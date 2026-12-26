// Two results of the field test, looked at closely: node detail.mjs, with both packages installed next to it.
import { compute } from '@fullstax/kaplan-meier-estimator'
import { icc } from '@statlab/core/methods/multivariate'

// Freireich and others (1963), the group with 6-MP: weeks to relapse, and 0 when the patient left without one
const weeks = [6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35]
const event = [1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0]
const show = (t, e) => Object.fromEntries(compute(t, e.map(Boolean)).map((p) => [`t${p.time}`, +p.rate.toFixed(4)]))
console.log('sorted  ', JSON.stringify(show(weeks, event)))
const back = weeks.map((_, i) => weeks.length - 1 - i)
console.log('reversed', JSON.stringify(show(back.map((i) => weeks[i]), back.map((i) => event[i]))))
const mixed = weeks.map((_, i) => (i * 8) % weeks.length)
console.log('mixed   ', JSON.stringify(show(mixed.map((i) => weeks[i]), mixed.map((i) => event[i]))), JSON.stringify(mixed.map((i) => weeks[i] + (event[i] ? '' : '+'))))

// Shrout and Fleiss (1979), table 2. Table 4 prints ICC(1,1) = .17, ICC(2,1) = .29, ICC(3,1) = .71
const judges = [[9, 2, 5, 8], [6, 1, 3, 2], [8, 4, 6, 8], [7, 1, 2, 6], [10, 5, 6, 9], [6, 2, 4, 7]]
console.log(JSON.stringify(icc(judges)))
