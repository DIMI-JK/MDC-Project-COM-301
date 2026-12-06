
import re
import numpy as np


def extract_linguistic_features(texts):

    features = []

    for text in texts:

        text = str(text)

        words = re.findall(r"\b\w+\b", text)

        word_count = len(words)
        char_count = len(text)

        avg_word_length = (
            sum(len(word) for word in words) / word_count
            if word_count else 0
        )

        exclamation_count = text.count("!")
        question_count = text.count("?")

        uppercase_count = sum(
            1 for char in text if char.isupper()
        )

        letter_count = sum(
            1 for char in text if char.isalpha()
        )

        uppercase_ratio = (
            uppercase_count / letter_count
            if letter_count else 0
        )

        repeated_punctuation = len(
            re.findall(r"[!?.,;:]{2,}", text)
        )

        first_person_count = len(
            re.findall(
                r"\b(?:i|me|my|mine|we|us|our|ours)\b",
                text.lower()
            )
        )

        features.append([
            word_count,
            char_count,
            avg_word_length,
            exclamation_count,
            question_count,
            uppercase_ratio,
            repeated_punctuation,
            first_person_count
        ])

    return np.asarray(features, dtype=float)
