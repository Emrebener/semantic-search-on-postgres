from clean import letters, strip_banner

TITLES = {letters("Undo a move"), letters("Undo a move in vim"), letters("What does ~ mean?")}


def test_a_post_without_a_banner_is_untouched():
    body = "Is this a possible duplicate: maybe?"
    assert strip_banner(body, TITLES) == body


def test_the_longest_known_title_is_removed():
    body = "> **Possible Duplicate:**   >  Undo a move in vim I moved a line."
    assert strip_banner(body, TITLES) == "I moved a line."


def test_punctuation_in_the_quoted_title_does_not_matter():
    body = "> **Possible Duplicate:**   >  What does `~` mean? I saw a tilde."
    assert strip_banner(body, TITLES) == "I saw a tilde."


def test_every_title_in_the_banner_is_removed():
    body = "> **Possible Duplicates:**   >  Some other title   >  Undo a move My post."
    assert strip_banner(body, TITLES) == "My post."


def test_an_unknown_title_is_cut_at_its_question_mark():
    body = "> **Possible Duplicate:**   >  Can I get it back? I deleted a file."
    assert strip_banner(body, TITLES) == "I deleted a file."
