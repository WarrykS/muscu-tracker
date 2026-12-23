from muscu.vapid import generate_vapid_key_pair, public_key_from_private


def test_vapid_public_key_is_derived_from_private_key() -> None:
    private_pem, public_key = generate_vapid_key_pair()

    assert public_key_from_private(private_pem) == public_key
    assert not public_key.endswith("=")
