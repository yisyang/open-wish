from api.loans import list_copies


def test_a_borrowed_copy_names_its_singer(db, borrowed_copy):
    assert list_copies()[0]["singer"] == borrowed_copy.singer
