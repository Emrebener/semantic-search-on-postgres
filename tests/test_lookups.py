from lookups import errors, flags


def test_flags_are_found_whole_and_configure_switches_are_not():
    body = "I ran `du --apparent-size` after ./configure --enable-shared --with-openssl and --all"
    assert flags(body) == {"--apparent-size"}


def test_an_error_line_is_told_apart_from_the_text_around_it():
    body = "I tried this:      $ rm -r x     rm: cannot remove `x': Permission denied      Why?"
    assert errors(body) == {"rm: cannot remove `x': Permission denied"}


def test_prose_about_an_error_is_not_an_error_line():
    assert errors("The server failed and I cannot log in") == set()
