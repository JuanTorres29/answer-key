const KEYS = {
 "questions": [
  {
   "id": "cox_regression",
   "name": "Cox regression",
   "ask": "In 1972, David Cox presented his regression with 42 patients who had leukemia. Half of them took the drug 6-MP, and several relapsed in the same week. What is the coefficient of the drug?",
   "why": "Patients who relapse in the same week are tied, and the method needs to know who went first. Nobody does, so each way fills the gap with a rule of its own. With no ties, the four answers are the same.",
   "source": [
    "G. Rodríguez",
    "https://grodri.github.io/survival/cox"
   ],
   "output": "the coefficient",
   "answers": [
    {
     "text": "−1.628",
     "name": "Cox’s own way with ties.",
     "right": "if you ask R, Stata or SAS for it",
     "write": [
      {
       "program": "R, survival",
       "parts": [
        "coxph(Surv(time, event) ~ x",
        ", ties = \"exact\"",
        ")"
       ]
      },
      {
       "program": "SAS",
       "parts": [
        "PROC PHREG; MODEL time*event(0) = x",
        " / TIES=DISCRETE",
        ";"
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "stcox x",
        ", exactp",
        ""
       ]
      }
     ]
    },
    {
     "text": "−1.598",
     "name": "Every order of those who are tied counts.",
     "right": "if you ask Stata or SAS for it",
     "write": [
      {
       "program": "SAS",
       "parts": [
        "PROC PHREG; MODEL time*event(0) = x",
        " / TIES=EXACT",
        ";"
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "stcox x",
        ", exactm",
        ""
       ]
      }
     ]
    },
    {
     "text": "−1.572",
     "name": "Efron’s way with ties.",
     "right": "if R or lifelines is grading",
     "write": [
      {
       "program": "R, survival",
       "parts": [
        "coxph(Surv(time, event) ~ x)",
        "",
        ""
       ]
      },
      {
       "program": "Python, lifelines",
       "parts": [
        "CoxPHFitter().fit(table, \"time\", \"event\")",
        "",
        ""
       ]
      },
      {
       "program": "Python, statsmodels",
       "parts": [
        "PHReg(time, x, status=event",
        ", ties=\"efron\"",
        ").fit()"
       ]
      },
      {
       "program": "Python, scikit-survival",
       "parts": [
        "CoxPHSurvivalAnalysis(",
        "ties=\"efron\"",
        ").fit(X, y)"
       ]
      },
      {
       "program": "SAS",
       "parts": [
        "PROC PHREG; MODEL time*event(0) = x",
        " / TIES=EFRON",
        ";"
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "stcox x",
        ", efron",
        ""
       ]
      }
     ]
    },
    {
     "text": "−1.509",
     "name": "Breslow’s way with ties.",
     "right": "if Stata, SAS, statsmodels or scikit-survival is grading",
     "write": [
      {
       "program": "R, survival",
       "parts": [
        "coxph(Surv(time, event) ~ x",
        ", ties = \"breslow\"",
        ")"
       ]
      },
      {
       "program": "Python, statsmodels",
       "parts": [
        "PHReg(time, x, status=event).fit()",
        "",
        ""
       ]
      },
      {
       "program": "Python, scikit-survival",
       "parts": [
        "CoxPHSurvivalAnalysis().fit(X, y)",
        "",
        ""
       ]
      },
      {
       "program": "SAS",
       "parts": [
        "PROC PHREG; MODEL time*event(0) = x;",
        "",
        ""
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "stcox x",
        "",
        ""
       ]
      }
     ]
    }
   ],
   "outputs": [
    {
     "name": "the coefficient",
     "gives": [
      -1.628244,
      -1.5981915,
      -1.5721251,
      -1.5091914
     ]
    },
    {
     "name": "the coefficient, with the placebo as 1 and the drug as 0",
     "gives": [
      1.628244,
      1.5981915,
      1.5721251,
      1.5091914
     ]
    },
    {
     "name": "the standard error of the coefficient",
     "gives": [
      0.43313133,
      0.42164727,
      0.41239672,
      0.40956445
     ]
    },
    {
     "name": "the hazard ratio of the drug",
     "gives": [
      0.19627394,
      0.20226198,
      0.20760352,
      0.22108868
     ]
    },
    {
     "name": "the hazard ratio of the placebo",
     "gives": [
      5.0949199,
      4.9440828,
      4.8168739,
      4.523072
     ]
    },
    {
     "name": "the low end of the hazard ratio of the drug, at 95%",
     "gives": [
      0.083980911,
      0.088513081,
      0.092512837,
      0.099070557
     ]
    },
    {
     "name": "the high end of the hazard ratio of the drug, at 95%",
     "gives": [
      0.45871685,
      0.46219056,
      0.4658729,
      0.49338778
     ]
    },
    {
     "name": "the z of the drug",
     "gives": [
      -3.7592385,
      -3.7903518,
      -3.812167,
      -3.6848692
     ]
    },
    {
     "name": "the likelihood ratio statistic",
     "gives": [
      16.252356,
      16.514568,
      16.351691,
      15.210857
     ]
    }
   ],
   "r": "library(survival)\n\nweeks   <- c(6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35,\n             1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23)\nrelapse <- c(1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, rep(1, 21))\ndrug    <- rep(c(1, 0), each = 21)\n\ncoef(coxph(Surv(weeks, relapse) ~ drug))                      # -1.572125\ncoef(coxph(Surv(weeks, relapse) ~ drug, ties = \"breslow\"))    # -1.509191\ncoef(coxph(Surv(weeks, relapse) ~ drug, ties = \"exact\"))      # -1.628244",
   "python": "import numpy as np\nfrom statsmodels.api import PHReg\n\nweeks = np.array([6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35,\n                  1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23])\nrelapse = np.array([1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0] + [1] * 21)\ndrug = np.array([1] * 21 + [0] * 21)\n\nprint(PHReg(weeks, drug, status=relapse).fit().params)                  # -1.509191\nprint(PHReg(weeks, drug, status=relapse, ties=\"efron\").fit().params)    # -1.572125"
  },
  {
   "id": "icc_agreement",
   "name": "Intraclass correlation",
   "ask": "Four judges score the same six subjects (Shrout and Fleiss, 1979). How far do they agree? Give the intraclass correlation of a single score.",
   "why": "One of the four scores much lower than the rest. Is that disagreement? And are these the only judges that matter, or a sample of all of them? Each form answers those two questions in its own way.",
   "source": [
    "D. Howell",
    "https://www.uvm.edu/~statdhtx/StatPages/icc/icc-overall.html"
   ],
   "output": "the agreement of a single score",
   "answers": [
    {
     "text": "0.166",
     "name": "One way, ICC(1,1). Each subject would have other judges.",
     "right": "if the R package irr is grading",
     "write": [
      {
       "program": "R, irr",
       "parts": [
        "icc(ratings)",
        "",
        ""
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "icc score subject",
        "",
        ""
       ]
      },
      {
       "program": "SPSS",
       "parts": [
        "RELIABILITY /VARIABLES=j1 j2 j3 j4 /ICC",
        "=MODEL(ONEWAY)",
        "."
       ]
      }
     ]
    },
    {
     "text": "0.290",
     "name": "Two ways and absolute agreement, ICC(2,1).",
     "right": "if Stata is grading",
     "write": [
      {
       "program": "R, irr",
       "parts": [
        "icc(ratings",
        ", model = \"twoway\", type = \"agreement\"",
        ")"
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "icc score subject judge",
        "",
        ""
       ]
      },
      {
       "program": "SPSS",
       "parts": [
        "RELIABILITY /VARIABLES=j1 j2 j3 j4 /ICC",
        "=MODEL(RANDOM) TYPE(ABSOLUTE)",
        "."
       ]
      }
     ]
    },
    {
     "text": "0.715",
     "name": "Consistency, ICC(3,1). It forgives a judge who always scores higher.",
     "right": "if SPSS is grading",
     "write": [
      {
       "program": "R, irr",
       "parts": [
        "icc(ratings",
        ", model = \"twoway\", type = \"consistency\"",
        ")"
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "icc score subject judge",
        ", consistency",
        ""
       ]
      },
      {
       "program": "SPSS",
       "parts": [
        "RELIABILITY /VARIABLES=j1 j2 j3 j4 /ICC.",
        "",
        ""
       ]
      }
     ]
    }
   ],
   "outputs": [
    {
     "name": "the agreement of a single score",
     "gives": [
      0.16574177,
      0.28976378,
      0.71484071
     ]
    },
    {
     "name": "the agreement of the average of the four judges",
     "gives": [
      0.44279713,
      0.62005055,
      0.90931554
     ]
    }
   ],
   "r": "scores <- rbind(c(9, 2, 5, 8), c(6, 1, 3, 2), c(8, 4, 6, 8),\n                c(7, 1, 2, 6), c(10, 5, 6, 9), c(6, 2, 4, 7))\n\nirr::icc(scores)$value                                            # 0.1657418\nirr::icc(scores, model = \"twoway\", type = \"agreement\")$value      # 0.2897638\nirr::icc(scores, model = \"twoway\", type = \"consistency\")$value    # 0.7148407",
   "python": ""
  },
  {
   "id": "random_effects",
   "name": "Random effects",
   "ask": "A textbook pools six studies, made up for the purpose, with random effects (Borenstein and others, 2009). What is the average effect?",
   "why": "The weight of each study depends on how far apart the true effects are, and there are several ways to estimate that.",
   "source": [
    "W. Viechtbauer",
    "https://wviechtb.github.io/meta_analysis_books/borenstein2009.html"
   ],
   "output": "the average effect",
   "answers": [
    {
     "text": "0.358",
     "name": "The variance between studies of DerSimonian and Laird.",
     "right": "if the textbook is grading",
     "write": [
      {
       "program": "R, metafor",
       "parts": [
        "rma(yi, vi",
        ", method = \"DL\"",
        ")"
       ]
      },
      {
       "program": "Python, statsmodels",
       "parts": [
        "combine_effects(effect, variance",
        ", method_re=\"dl\"",
        ")"
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "meta summarize",
        ", random(dlaird)",
        ""
       ]
      }
     ]
    },
    {
     "text": "0.360",
     "name": "The variance between studies by restricted maximum likelihood.",
     "right": "if metafor or Stata is grading",
     "write": [
      {
       "program": "R, metafor",
       "parts": [
        "rma(yi, vi)",
        "",
        ""
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "meta summarize",
        "",
        ""
       ]
      }
     ]
    },
    {
     "text": "0.366",
     "name": "The variance between studies of Paule and Mandel.",
     "right": "if statsmodels is grading",
     "write": [
      {
       "program": "R, metafor",
       "parts": [
        "rma(yi, vi",
        ", method = \"PM\"",
        ")"
       ]
      },
      {
       "program": "Python, statsmodels",
       "parts": [
        "combine_effects(effect, variance)",
        "",
        ""
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "meta summarize",
        ", random(ebayes)",
        ""
       ]
      }
     ]
    }
   ],
   "outputs": [
    {
     "name": "the average effect",
     "gives": [
      0.35822942,
      0.36038537,
      0.36597042
     ]
    },
    {
     "name": "the standard error of the average effect",
     "gives": [
      0.10524356,
      0.10084281,
      0.092241283
     ]
    },
    {
     "name": "the low end of the 95% interval",
     "gives": [
      0.15195584,
      0.16273708,
      0.18518082
     ]
    },
    {
     "name": "the high end of the 95% interval",
     "gives": [
      0.56450301,
      0.55803365,
      0.54676001
     ]
    },
    {
     "name": "the variance between studies",
     "gives": [
      0.037311312,
      0.032106857,
      0.022712907
     ]
    },
    {
     "name": "the standard deviation between studies",
     "gives": [
      0.19316136,
      0.17918386,
      0.15070802
     ]
    },
    {
     "name": "Q",
     "gives": [
      12.003253,
      12.003253,
      12.003253
     ]
    },
    {
     "name": "I², from Q",
     "gives": [
      58.344625,
      58.344625,
      58.344625
     ]
    },
    {
     "name": "I², as metafor works it out",
     "gives": [
      58.344625,
      54.654234,
      46.022761
     ]
    }
   ],
   "r": "library(metafor)\n\neffect   <- c(0.09452437, 0.27735640, 0.36654635, 0.66438510, 0.46180798, 0.18516464)\nvariance <- c(0.03294729, 0.03070488, 0.04987975, 0.01051408, 0.04266460, 0.02342033)\n\ncoef(rma(effect, variance))                   # 0.3604\ncoef(rma(effect, variance, method = \"DL\"))    # 0.3582\ncoef(rma(effect, variance, method = \"PM\"))    # 0.3660",
   "python": "import numpy as np\nfrom statsmodels.stats.meta_analysis import combine_effects\n\neffect = np.array([0.09452437, 0.27735640, 0.36654635, 0.66438510, 0.46180798, 0.18516464])\nvariance = np.array([0.03294729, 0.03070488, 0.04987975, 0.01051408, 0.04266460, 0.02342033])\n\nprint(combine_effects(effect, variance).mean_effect_re)                    # 0.3660\nprint(combine_effects(effect, variance, method_re=\"dl\").mean_effect_re)    # 0.3582"
  },
  {
   "id": "kaplan_meier",
   "name": "Kaplan-Meier",
   "ask": "At week 6, 85.7% of the 21 patients who took 6-MP are still in remission, by Kaplan and Meier. What is the standard error of that share?",
   "why": "R keeps the error of the logarithm in the column std.err of survfit(), and gives the error of the curve in the column std.err of its summary(). It is the same name for two numbers.",
   "source": [
    "G. Rodríguez",
    "https://grodri.github.io/demography/kaplanmeier"
   ],
   "output": "the standard error in week 6",
   "answers": [
    {
     "text": "0.076",
     "name": "The error of the curve, by Greenwood’s formula.",
     "right": "if Stata, statsmodels or summary() in R is grading",
     "write": [
      {
       "program": "R, survival",
       "parts": [
        "summary(survfit(Surv(time, event) ~ 1))$std.err",
        "",
        ""
       ]
      },
      {
       "program": "Python, statsmodels",
       "parts": [
        "SurvfuncRight(time, event).surv_prob_se",
        "",
        ""
       ]
      },
      {
       "program": "Stata",
       "parts": [
        "sts list",
        "",
        ""
       ]
      }
     ]
    },
    {
     "text": "0.089",
     "name": "The error of the logarithm of the curve.",
     "right": "if survfit() in R is grading",
     "write": [
      {
       "program": "R, survival",
       "parts": [
        "survfit(Surv(time, event) ~ 1)$std.err",
        "",
        ""
       ]
      }
     ]
    }
   ],
   "outputs": [
    {
     "name": "the curve in week 6",
     "gives": [
      0.85714286,
      0.85714286
     ]
    },
    {
     "name": "the curve in week 7",
     "gives": [
      0.80672269,
      0.80672269
     ]
    },
    {
     "name": "the curve in week 10",
     "gives": [
      0.75294118,
      0.75294118
     ]
    },
    {
     "name": "the curve in week 13",
     "gives": [
      0.69019608,
      0.69019608
     ]
    },
    {
     "name": "the curve in week 16",
     "gives": [
      0.62745098,
      0.62745098
     ]
    },
    {
     "name": "the curve in week 22",
     "gives": [
      0.53781513,
      0.53781513
     ]
    },
    {
     "name": "the curve in week 23",
     "gives": [
      0.44817927,
      0.44817927
     ]
    },
    {
     "name": "the standard error in week 6",
     "gives": [
      0.076360355,
      0.089087081
     ]
    },
    {
     "name": "the standard error in week 7",
     "gives": [
      0.086935285,
      0.10776353
     ]
    },
    {
     "name": "the standard error in week 10",
     "gives": [
      0.096349653,
      0.12796438
     ]
    },
    {
     "name": "the standard error in week 13",
     "gives": [
      0.10681471,
      0.15475995
     ]
    },
    {
     "name": "the standard error in week 16",
     "gives": [
      0.11405387,
      0.18177335
     ]
    },
    {
     "name": "the standard error in week 22",
     "gives": [
      0.12823375,
      0.23843463
     ]
    },
    {
     "name": "the standard error in week 23",
     "gives": [
      0.13459146,
      0.30030719
     ]
    }
   ],
   "r": "library(survival)\n\nweeks   <- c(6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35)\nrelapse <- c(1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0)\ncurve   <- survfit(Surv(weeks, relapse) ~ 1)\n\ncurve$std.err[1]             # 0.08908708\nsummary(curve)$std.err[1]    # 0.07636035",
   "python": "import numpy as np\nfrom statsmodels.api import SurvfuncRight\n\nweeks = np.array([6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35])\nrelapse = np.array([1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0])\n\nprint(SurvfuncRight(weeks, relapse).surv_prob_se[0])    # 0.07636035"
  },
  {
   "id": "logrank_test",
   "name": "Log-rank test",
   "ask": "The drug against the placebo, with the same 42 patients. What is the log-rank statistic?",
   "why": "The short form adds (observed − expected)² / expected over the two groups. The other divides by the exact variance, and comes out larger.",
   "source": [
    "T. O’Brien",
    "https://webpages.math.luc.edu/~tobrien/courses/newab/SurviveHO1.pdf"
   ],
   "output": "the statistic",
   "answers": [
    {
     "text": "15.23",
     "name": "The short form, for a day without a computer.",
     "right": "if you work it out by hand",
     "write": [
      {
       "program": "R, survival",
       "parts": [
        "the two numbers under (O-E)^2/E in survdiff(), added",
        "",
        ""
       ]
      }
     ]
    },
    {
     "text": "16.79",
     "name": "With the exact variance, the hypergeometric one.",
     "right": "if a program is grading",
     "write": [
      {
       "program": "R, survival",
       "parts": [
        "survdiff(Surv(time, event) ~ group)",
        "",
        ""
       ]
      },
      {
       "program": "Python, statsmodels",
       "parts": [
        "survdiff(time, event, group)",
        "",
        ""
       ]
      },
      {
       "program": "Python, lifelines",
       "parts": [
        "multivariate_logrank_test(time, group, event)",
        "",
        ""
       ]
      },
      {
       "program": "Python, scikit-survival",
       "parts": [
        "compare_survival(y, group)",
        "",
        ""
       ]
      },
      {
       "program": "SAS",
       "parts": [
        "PROC LIFETEST; TIME time*event(0); STRATA group;",
        "",
        ""
       ]
      }
     ]
    }
   ],
   "outputs": [
    {
     "name": "the relapses expected with the drug",
     "gives": [
      19.250501,
      19.250501
     ]
    },
    {
     "name": "the relapses expected with the placebo",
     "gives": [
      10.749499,
      10.749499
     ]
    },
    {
     "name": "the statistic",
     "gives": [
      15.23285,
      16.792941
     ]
    },
    {
     "name": "the p-value",
     "gives": [
      9.5035813e-05,
      4.1688091e-05
     ]
    }
   ],
   "r": "library(survival)\n\nweeks   <- c(6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35,\n             1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23)\nrelapse <- c(1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, rep(1, 21))\ndrug    <- rep(c(1, 0), each = 21)\ntest    <- survdiff(Surv(weeks, relapse) ~ drug)\n\ntest$chisq                                 # 16.79294\nsum((test$obs - test$exp)^2 / test$exp)    # 15.23285",
   "python": "import numpy as np\nfrom statsmodels.duration.survfunc import survdiff\n\nweeks = np.array([6, 6, 6, 6, 7, 9, 10, 10, 11, 13, 16, 17, 19, 20, 22, 23, 25, 32, 32, 34, 35,\n                  1, 1, 2, 2, 3, 4, 4, 5, 5, 8, 8, 8, 8, 11, 11, 12, 12, 15, 17, 22, 23])\nrelapse = np.array([1, 1, 1, 0, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0] + [1] * 21)\ndrug = np.array([1] * 21 + [0] * 21)\n\nstatistic, p_value = survdiff(weeks, relapse, drug)\nprint(statistic)    # 16.79294"
  },
  {
   "id": "mantel_haenszel",
   "name": "Mantel-Haenszel",
   "ask": "The six largest graduate departments of Berkeley, in 1973. Department by department, what is the odds ratio of admission between men and women (Mantel and Haenszel)?",
   "why": "It is one result, read from each side: 1 / 0.905 is 1.105. Which one a program gives depends on the order of the rows and the columns, and its output seldom says who is compared with whom.",
   "source": [
    "the help of R",
    "https://www.datanovia.com/learn/biostatistics/categorical/cochran-mantel-haenszel-test-in-r"
   ],
   "output": "the odds ratio",
   "answers": [
    {
     "text": "0.905",
     "name": "The odds of the men over those of the women.",
     "right": "if the question is about the men",
     "write": [
      {
       "program": "R",
       "parts": [
        "mantelhaen.test(UCBAdmissions)",
        "",
        ""
       ]
      },
      {
       "program": "Python, statsmodels",
       "parts": [
        "StratifiedTable(tables).oddsratio_pooled",
        "",
        ""
       ]
      }
     ]
    },
    {
     "text": "1.105",
     "name": "The odds of the women over those of the men.",
     "right": "if the question is about the women",
     "write": [
      {
       "program": "R",
       "parts": [
        "mantelhaen.test(UCBAdmissions[, 2:1, ])",
        "",
        ""
       ]
      },
      {
       "program": "Python, statsmodels",
       "parts": [
        "StratifiedTable([t[:, ::-1] for t in tables]).oddsratio_pooled",
        "",
        ""
       ]
      }
     ]
    }
   ],
   "outputs": [
    {
     "name": "the odds ratio",
     "gives": [
      0.90469683,
      1.1053427
     ]
    },
    {
     "name": "the logarithm of the odds ratio",
     "gives": [
      -0.10015539,
      0.10015539
     ]
    },
    {
     "name": "the low end of the 95% interval",
     "gives": [
      0.77190736,
      0.94310283
     ]
    },
    {
     "name": "the high end of the 95% interval",
     "gives": [
      1.0603298,
      1.2954922
     ]
    }
   ],
   "r": "# R brings the data: UCBAdmissions\nmantelhaen.test(UCBAdmissions)$estimate             # 0.9046968\nmantelhaen.test(UCBAdmissions[, 2:1, ])$estimate    # 1.105343",
   "python": "import numpy as np\nfrom statsmodels.stats.contingency_tables import StratifiedTable\n\n# one table per department: the first row is admitted, and the first column is men\ntables = [np.array(table, float) for table in (\n    [[512, 89], [313, 19]], [[353, 17], [207, 8]], [[120, 202], [205, 391]],\n    [[138, 131], [279, 244]], [[53, 94], [138, 299]], [[22, 24], [351, 317]],\n)]\n\nprint(StratifiedTable(tables).oddsratio_pooled)                           # 0.9046968\nprint(StratifiedTable([t[:, ::-1] for t in tables]).oddsratio_pooled)     # 1.105343"
  },
  {
   "id": "mack_chain_ladder",
   "name": "Mack chain ladder",
   "ask": "Claims of the Reinsurance Association of America. By chain ladder, the reserve of 1982 is 154. What is its standard error, by Mack’s method?",
   "why": "The last step of the triangle has been seen only once, and a variance needs two. Mack wrote a rule for that gap. The packages extend a straight line through the logarithms of the other steps.",
   "source": [
    "the guide of ChainLadder",
    "https://cran.r-project.org/web/packages/ChainLadder/vignettes/ChainLadder.html"
   ],
   "output": "the standard error of the reserve of 1982",
   "answers": [
    {
     "text": "143",
     "name": "The last variance from a straight line through the logarithms of the others.",
     "right": "if ChainLadder in R or chainladder in Python is grading",
     "write": [
      {
       "program": "R, ChainLadder",
       "parts": [
        "MackChainLadder(triangle)",
        "",
        ""
       ]
      },
      {
       "program": "Python, chainladder",
       "parts": [
        "MackChainladder().fit(Development().fit_transform(triangle))",
        "",
        ""
       ]
      }
     ]
    },
    {
     "text": "206",
     "name": "The last variance by Mack’s own rule.",
     "right": "if Mack is grading",
     "write": [
      {
       "program": "R, ChainLadder",
       "parts": [
        "MackChainLadder(triangle",
        ", est.sigma = \"Mack\"",
        ")"
       ]
      },
      {
       "program": "Python, chainladder",
       "parts": [
        "MackChainladder().fit(Development(",
        "sigma_interpolation=\"mack\"",
        ").fit_transform(triangle))"
       ]
      }
     ]
    }
   ],
   "outputs": [
    {
     "name": "the reserve of 1982",
     "gives": [
      153.95392,
      153.95392
     ]
    },
    {
     "name": "the reserve of 1983",
     "gives": [
      617.37092,
      617.37092
     ]
    },
    {
     "name": "the reserve of 1984",
     "gives": [
      1636.1422,
      1636.1422
     ]
    },
    {
     "name": "the reserve of 1985",
     "gives": [
      2746.7363,
      2746.7363
     ]
    },
    {
     "name": "the reserve of 1986",
     "gives": [
      3649.1032,
      3649.1032
     ]
    },
    {
     "name": "the reserve of 1987",
     "gives": [
      5435.3026,
      5435.3026
     ]
    },
    {
     "name": "the reserve of 1988",
     "gives": [
      10907.193,
      10907.193
     ]
    },
    {
     "name": "the reserve of 1989",
     "gives": [
      10649.984,
      10649.984
     ]
    },
    {
     "name": "the reserve of 1990",
     "gives": [
      16339.443,
      16339.443
     ]
    },
    {
     "name": "the whole reserve",
     "gives": [
      52135.228,
      52135.228
     ]
    },
    {
     "name": "the standard error of the reserve of 1982",
     "gives": [
      142.93172,
      206.22006
     ]
    },
    {
     "name": "the standard error of the reserve of 1983",
     "gives": [
      592.1483,
      623.37667
     ]
    },
    {
     "name": "the standard error of the reserve of 1984",
     "gives": [
      712.85392,
      747.17523
     ]
    },
    {
     "name": "the standard error of the reserve of 1985",
     "gives": [
      1452.0903,
      1469.4571
     ]
    },
    {
     "name": "the standard error of the reserve of 1986",
     "gives": [
      1994.9878,
      2001.8569
     ]
    },
    {
     "name": "the standard error of the reserve of 1987",
     "gives": [
      2203.8385,
      2209.2421
     ]
    },
    {
     "name": "the standard error of the reserve of 1988",
     "gives": [
      5354.3405,
      5357.8693
     ]
    },
    {
     "name": "the standard error of the reserve of 1989",
     "gives": [
      6331.543,
      6333.1659
     ]
    },
    {
     "name": "the standard error of the reserve of 1990",
     "gives": [
      24565.776,
      24566.288
     ]
    },
    {
     "name": "the standard error of the whole reserve",
     "gives": [
      26880.74,
      26909.011
     ]
    }
   ],
   "r": "library(ChainLadder)    # it brings the data: RAA\n\nsummary(MackChainLadder(RAA))$ByOrigin$Mack.S.E[2]                        # 142.9317\nsummary(MackChainLadder(RAA, est.sigma = \"Mack\"))$ByOrigin$Mack.S.E[2]    # 206.2201",
   "python": "import chainladder as cl\n\nraa = cl.load_sample(\"raa\")\n\nfor rule in (\"log-linear\", \"mack\"):    # 142.9317, 206.2201\n    steps = cl.Development(sigma_interpolation=rule).fit_transform(raa)\n    print(cl.MackChainladder().fit(steps).summary_.to_frame()[\"Mack Std Err\"].iloc[1])"
  },
  {
   "id": "one_year_reserve_risk",
   "name": "One-year reserve risk",
   "ask": "The triangle of Merz and Wüthrich (2008). By chain ladder, the reserve of the second year is 4,378. How far can it move in one year? Give its standard error.",
   "why": "It is the gap of the question before: the last step of the triangle has been seen only once. Here, one way of filling it gives almost three times the other.",
   "source": [
    "M. Merz and M. V. Wüthrich",
    "https://www.casact.org/pubs/forum/08fforum/21merz_wuetrich.pdf"
   ],
   "output": "the one-year error of the second year",
   "answers": [
    {
     "text": "566",
     "name": "The last variance by Mack’s own rule.",
     "right": "if Merz and Wüthrich are grading",
     "write": [
      {
       "program": "R, ChainLadder",
       "parts": [
        "CDR(MackChainLadder(triangle",
        ", est.sigma = \"Mack\"",
        "))"
       ]
      }
     ]
    },
    {
     "text": "1,578",
     "name": "The last variance from a straight line through the logarithms of the others.",
     "right": "if ChainLadder in R is grading",
     "write": [
      {
       "program": "R, ChainLadder",
       "parts": [
        "CDR(MackChainLadder(triangle))",
        "",
        ""
       ]
      }
     ]
    }
   ],
   "outputs": [
    {
     "name": "the reserve of the second year",
     "gives": [
      4377.6698,
      4377.6698
     ]
    },
    {
     "name": "the reserve of the third year",
     "gives": [
      9347.4766,
      9347.4766
     ]
    },
    {
     "name": "the reserve of the fourth year",
     "gives": [
      28392.406,
      28392.406
     ]
    },
    {
     "name": "the reserve of the fifth year",
     "gives": [
      51444.021,
      51444.021
     ]
    },
    {
     "name": "the reserve of the sixth year",
     "gives": [
      111811.12,
      111811.12
     ]
    },
    {
     "name": "the reserve of the seventh year",
     "gives": [
      187084.18,
      187084.18
     ]
    },
    {
     "name": "the reserve of the eighth year",
     "gives": [
      411864.23,
      411864.23
     ]
    },
    {
     "name": "the reserve of the ninth year",
     "gives": [
      1433505.0,
      1433505.0
     ]
    },
    {
     "name": "the whole reserve",
     "gives": [
      2237826.1,
      2237826.1
     ]
    },
    {
     "name": "the one-year error of the second year",
     "gives": [
      566.17439,
      1577.5819
     ]
    },
    {
     "name": "the one-year error of the third year",
     "gives": [
      1486.5603,
      1668.9572
     ]
    },
    {
     "name": "the one-year error of the fourth year",
     "gives": [
      3923.0986,
      3984.0681
     ]
    },
    {
     "name": "the one-year error of the fifth year",
     "gives": [
      9722.8598,
      9748.4629
     ]
    },
    {
     "name": "the one-year error of the sixth year",
     "gives": [
      28442.622,
      28451.95
     ]
    },
    {
     "name": "the one-year error of the seventh year",
     "gives": [
      20954.287,
      20966.037
     ]
    },
    {
     "name": "the one-year error of the eighth year",
     "gives": [
      28119.318,
      28127.858
     ]
    },
    {
     "name": "the one-year error of the ninth year",
     "gives": [
      53320.821,
      53325.345
     ]
    },
    {
     "name": "the one-year error of the whole reserve",
     "gives": [
      81080.547,
      81336.658
     ]
    }
   ],
   "r": "library(ChainLadder)    # it brings the data: MW2008\n\nCDR(MackChainLadder(MW2008))[2, \"CDR(1)S.E.\"]                        # 1577.582\nCDR(MackChainLadder(MW2008, est.sigma = \"Mack\"))[2, \"CDR(1)S.E.\"]    # 566.1744",
   "python": ""
  },
  {
   "id": "buhlmann_straub",
   "name": "Bühlmann-Straub",
   "ask": "Bodily injury claims in five states, over twelve quarters (Hachemeister, 1975). What is the collective premium of Bühlmann and Straub?",
   "why": "An average of five states needs weights: the volume of each one, or how far its experience can be trusted. And that trust depends on the variance between states, which can be worked out once, or again and again until it settles.",
   "source": [
    "V. Goulet",
    "https://cran.r-project.org/web/packages/actuar/vignettes/credibility.pdf"
   ],
   "output": "the collective premium",
   "answers": [
    {
     "text": "1,684",
     "name": "The average weighted by credibility, with unbiased variances.",
     "right": "if the R package actuar is grading",
     "write": [
      {
       "program": "R, actuar",
       "parts": [
        "cm(~group, data, ratios = r1:r12, weights = w1:w12)",
        "",
        ""
       ]
      }
     ]
    },
    {
     "text": "1,689",
     "name": "The variance between states by iteration, as Bichsel and Straub did.",
     "right": "if you ask actuar for it",
     "write": [
      {
       "program": "R, actuar",
       "parts": [
        "cm(~group, data, ratios = r1:r12, weights = w1:w12",
        ", method = \"iterative\"",
        ")"
       ]
      }
     ]
    },
    {
     "text": "1,865",
     "name": "The average weighted by volume.",
     "right": "if the textbook Loss Data Analytics is grading",
     "write": [
      {
       "program": "By hand",
       "parts": [
        "sum(claims * volume) / sum(volume)",
        "",
        ""
       ]
      }
     ]
    }
   ],
   "outputs": [
    {
     "name": "the collective premium",
     "gives": [
      1683.7134,
      1688.895,
      1865.4042
     ]
    },
    {
     "name": "the variance between states",
     "gives": [
      89638.726,
      64366.507,
      89638.726
     ]
    },
    {
     "name": "the variance within states",
     "gives": [
      139120030.0,
      139120030.0,
      139120030.0
     ]
    },
    {
     "name": "the credibility of state 1",
     "gives": [
      0.9847404,
      0.97887559,
      0.9847404
     ]
    },
    {
     "name": "the credibility of state 2",
     "gives": [
      0.92763522,
      0.90200687,
      0.92763522
     ]
    },
    {
     "name": "the credibility of state 3",
     "gives": [
      0.89847536,
      0.86403358,
      0.89847536
     ]
    },
    {
     "name": "the credibility of state 4",
     "gives": [
      0.72790921,
      0.65765163,
      0.72790921
     ]
    },
    {
     "name": "the credibility of state 5",
     "gives": [
      0.95879115,
      0.94352507,
      0.95879115
     ]
    },
    {
     "name": "the premium of state 1",
     "gives": [
      2055.1654,
      2053.0626,
      2057.9379
     ]
    },
    {
     "name": "the premium of state 2",
     "gives": [
      1523.7063,
      1528.6346,
      1536.8543
     ]
    },
    {
     "name": "the premium of state 3",
     "gives": [
      1793.4436,
      1789.9418,
      1811.8897
     ]
    },
    {
     "name": "the premium of state 4",
     "gives": [
      1442.9665,
      1467.9773,
      1492.4029
     ]
    },
    {
     "name": "the premium of state 5",
     "gives": [
      1603.2854,
      1604.8586,
      1610.7727
     ]
    }
   ],
   "r": "library(actuar)    # it brings the data: hachemeister\n\nonce <- cm(~state, hachemeister,\n           ratios = ratio.1:ratio.12, weights = weight.1:weight.12)\nmore <- cm(~state, hachemeister, method = \"iterative\",\n           ratios = ratio.1:ratio.12, weights = weight.1:weight.12)\nclaims <- hachemeister[, 2:13]\nvolume <- hachemeister[, 14:25]\n\nonce$means[[1]]                       # 1683.713\nmore$means[[1]]                       # 1688.895\nsum(claims * volume) / sum(volume)    # 1865.404",
   "python": ""
  }
 ],
 "study": {
  "written": [
   {
    "name": "Benjamini-Hochberg",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Cluster mean",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Intraclass correlation",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Kaplan-Meier",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Log-rank test",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Mack chain ladder",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Mantel-Haenszel",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Clustered errors",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Random effects",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Stratified mean",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     1
    ]
   },
   {
    "name": "Two-way clustered errors",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     2
    ]
   },
   {
    "name": "Cox regression",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     0,
     2,
     2
    ]
   },
   {
    "name": "Post-stratified mean",
    "full": [
     1,
     1,
     1,
     0,
     2,
     2
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     1,
     1,
     1,
     1,
     0
    ]
   },
   {
    "name": "Bühlmann-Straub",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     0,
     2,
     2,
     2,
     2
    ]
   },
   {
    "name": "Newey-West errors",
    "full": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     0,
     0,
     0,
     0,
     2,
     2
    ]
   },
   {
    "name": "One-year reserve risk",
    "full": [
     1,
     0,
     0,
     0,
     0,
     2
    ],
    "key": [
     1,
     1,
     1,
     1,
     1,
     1
    ],
    "short": [
     1,
     0,
     0,
     0,
     0,
     0
    ]
   }
  ],
  "told": {
   "haiku alone": 13,
   "haiku asked": 29,
   "haiku key": 28,
   "haiku skill": 29,
   "sonnet alone": 21,
   "sonnet asked": 29,
   "sonnet key": 29,
   "sonnet skill": 29
  }
 }
};
