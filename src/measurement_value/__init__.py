"""What is a measurement worth to a forecast? The bench that the research lines share.

Every line of ``research/`` asks the same kind of question: a forecaster already knows some things;
how much better is the forecast when one more kind of measurement is known as well? This package
holds the parts of the answer that do not depend on the planet:

``steps``    which information a model may use, and when that information is known
``bench``    forecasts of blocks that the model has not seen, gains with intervals, the verdict
``margins``  what a smaller error is worth to somebody who must not exceed a limit
``rates``    how often the bench errs in worlds whose answer is known
``lines``    the register of the research lines and of the gates they have passed

The forecasts come from the engine of the main analysis (``polar_precursor.validation``), which
the tests hold against a second implementation. That package knows nothing of this one.
"""
