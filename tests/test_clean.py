from audiobook.clean import normalize, number_words, strip_page_furniture


def test_numbers():
    assert number_words(0) == "zero"
    assert number_words(42) == "forty-two"
    assert number_words(1234567) == "one million two hundred and thirty-four thousand five hundred and sixty-seven"
    assert number_words(105) == "one hundred and five"


def test_normalize():
    out = normalize("Dr. Smith paid $5 on 12 May 1984, 50% of 1,200.5 units.")
    assert out == ("Doctor Smith paid five dollars on twelve May nineteen eighty-four, "
                   "fifty percent of one thousand two hundred point five units.")
    assert normalize("In 2005 and 2024.") == "In two thousand five and twenty twenty-four."
    assert normalize("exam-\nple") == "example"


def test_page_furniture():
    pages = [f"My Book Title\nBody text {i}.\nPage {i}" for i in range(1, 7)]
    out = strip_page_furniture(pages)
    assert "My Book Title" not in out and "Page" not in out and "Body text 3." in out
