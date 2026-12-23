import unittest

from benchmark_speech import characters, edit_distance, select_language, words


class SpeechScoringTests(unittest.TestCase):
    def test_tamil_keeps_vowel_marks_attached_to_words(self):
        reference = words("வணக்கம், தமிழ் மொழி!")
        hypothesis = words("வணக்கம் தமிழ் மொழி")
        self.assertEqual(["வணக்கம்", "தமிழ்", "மொழி"], reference)
        self.assertEqual(0, edit_distance(reference, hypothesis))

    def test_tamil_normalization_equates_composed_and_decomposed_text(self):
        composed = "கோவில்"
        decomposed = "கோவில்"
        self.assertEqual(words(composed), words(decomposed))

    def test_english_case_punctuation_and_contractions(self):
        self.assertEqual(words("Don't stop, JARVIS!"), ["don't", "stop", "jarvis"])
        self.assertEqual(words("don’t stop jarvis"), ["don't", "stop", "jarvis"])

    def test_mixed_tamil_and_english(self):
        self.assertEqual(
            words("Jarvis, நாளை 5 மணிக்கு remind me!"),
            ["jarvis", "நாளை", "5", "மணிக்கு", "remind", "me"],
        )

    def test_silence_scores_zero_for_empty_reference_and_counts_insertions(self):
        self.assertEqual([], words("  … "))
        self.assertEqual(0, edit_distance([], []))
        self.assertEqual(1, edit_distance([], words("hello")))
        self.assertEqual(1, edit_distance(words("hello"), []))

    def test_codepoint_cer_uses_unicode_normalization_and_ignores_punctuation(self):
        self.assertEqual(characters("கோவில்!"), characters("கோவில்"))
        self.assertEqual(1, edit_distance(characters("cat"), characters("cats")))

    def test_auto_language_selected_per_reference_script(self):
        self.assertEqual("ta", select_language("வணக்கம் தமிழ்"))
        self.assertEqual("en", select_language("Hello Jarvis"))
        self.assertEqual("auto", select_language("Hello வணக்கம்"))
        self.assertEqual("en", select_language("வணக்கம்", "en"))


if __name__ == "__main__":
    unittest.main()
