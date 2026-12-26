"""Functions that other people wrote by hand and keep on GitHub: how many give the published number?

In this order, all with `python -m experiment.by_hand.` in front:

    find search     asks GitHub for the names that these functions usually have
    find get        downloads the files, as text
    extract         keeps the functions that do the calculation and need no other file
    given           the data that each one gets, and the numbers that count as right
    (run.sh)        runs each one alone, in another machine
    judge           compares what came out with the numbers
    find dates      when each file was last changed
    table make      writes results/by_hand.csv, without names
    table           counts it

run.sh runs code of strangers. Do it only in a machine that you can throw away, never in yours: it
takes away the network and the rights of each function, and that is not a guarantee. Extract ran with
Python 3.14, because it reads a few files that earlier versions cannot.

The list of files stays out, because it names people.
"""
