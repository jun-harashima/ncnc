import math
from typing import Dict, List

import pandas as pd
from tqdm import tqdm

from ncnc.logging import logger


def calc_c_value(df: pd.DataFrame) -> pd.DataFrame:
    ngrams: List[str] = df.index.tolist()

    logger.info('started setting df["|a|"]')
    df["|a|"] = [len(ngram.split()) for ngram in tqdm(ngrams)]

    logger.info('started setting df["longer ngrams"]')
    ngram_to_longer_ngrams = _get_longer_ngrams(ngrams)
    df["longer ngrams"] = [ngram_to_longer_ngrams[ngram] for ngram in ngrams]

    # number of longer ngrams that contain the ngram
    logger.info('started setting df["c(a)"]')
    df["c(a)"] = [len(ngram_to_longer_ngrams[ngram]) for ngram in tqdm(ngrams)]

    # total frequency of the longer ngrams
    logger.info('started setting df["t(a)"]')
    ngram_to_f = dict(zip(ngrams, df["f(a)"].tolist()))
    df["t(a)"] = [
        _calc_t(ngram, ngram_to_f, ngram_to_longer_ngrams) for ngram in tqdm(ngrams)
    ]

    logger.info('started setting df["c-value"]')
    df["c-value"] = [
        _calc_c_value(length, f, c, t)
        for length, f, c, t in zip(
            tqdm(df["|a|"].tolist()),
            df["f(a)"].tolist(),
            df["c(a)"].tolist(),
            df["t(a)"].tolist(),
        )
    ]

    return df


def _get_longer_ngrams(ngrams: List[str]) -> Dict[str, List[str]]:
    """Return the longer ngrams that contain each ngram.

    Instead of comparing all pairs of ngrams, look up every shorter ngram
    contained in each ngram, which is much faster when there are many ngrams.
    """
    ngram_to_longer_ngrams: Dict[str, List[str]] = {ngram: [] for ngram in ngrams}

    for longer_ngram in tqdm(ngrams):
        words = longer_ngram.split(" ")
        for start in range(len(words)):
            # exclude the longer ngram itself
            stop = len(words) if start > 0 else len(words) - 1
            for end in range(start + 1, stop + 1):
                ngram = " ".join(words[start:end])
                longer_ngrams = ngram_to_longer_ngrams.get(ngram)
                # the ngram may occur twice or more in the longer ngram
                if longer_ngrams is not None and longer_ngram not in longer_ngrams:
                    longer_ngrams.append(longer_ngram)

    return ngram_to_longer_ngrams


def _calc_t(
    ngram: str,
    ngram_to_f: Dict[str, int],
    ngram_to_longer_ngrams: Dict[str, List[str]],
) -> int:
    longer_ngrams = ngram_to_longer_ngrams[ngram]

    # total frequency of longer ngrams of the ngram
    t1 = sum(ngram_to_f[longer_ngram] for longer_ngram in longer_ngrams)

    # total frequency of longer ngrams of longer ngrams of the ngram
    t2 = sum(
        ngram_to_f[_longer_ngram]
        for longer_ngram in longer_ngrams
        for _longer_ngram in ngram_to_longer_ngrams[longer_ngram]
    )

    return t1 - t2


def _calc_c_value(length: int, f: int, c: int, t: int) -> float:
    c_value: float = 0.0
    try:
        if c == 0:
            c_value = math.log2(length) * f
        else:
            c_value = math.log2(length) * (f - 1 / c * t)
    except ValueError:
        logger.warning(
            "the following row could not be preprocessed: "
            f"|a|={length}, f(a)={f}, c(a)={c}, t(a)={t}"
        )

    return c_value
