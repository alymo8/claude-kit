from src.slug import slugify


def test_lowercases_and_dashes():
    assert slugify("Hello World") == "hello-world"


def test_drops_punctuation():
    assert slugify("Hi, there!") == "hi-there"
