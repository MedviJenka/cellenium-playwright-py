import pytest


@pytest.fixture(scope='function')
def pre_setup() -> None:
    print('pre-setup')


def test(pre_setup) -> None:
    print('hi')

def test_2(pre_setup) -> None:
    print('hi2')