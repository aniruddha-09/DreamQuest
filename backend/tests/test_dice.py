from backend.app.utils.dice import (
    roll_dice, roll_d20, roll_d6, stat_roll,
    skill_check, combat_roll, calculate_stat_modifier,
    RACES, CLASSES, GENRES, DIFFICULTIES,
)


def test_roll_dice():
    rolls, total = roll_dice(2, 6)
    assert len(rolls) == 2
    assert all(1 <= r <= 6 for r in rolls)
    assert total == sum(rolls)


def test_roll_d20():
    for _ in range(100):
        assert 1 <= roll_d20() <= 20


def test_roll_d6():
    for _ in range(100):
        assert 1 <= roll_d6() <= 6


def test_stat_roll():
    for _ in range(50):
        val = stat_roll()
        assert 3 <= val <= 18


def test_calculate_stat_modifier():
    assert calculate_stat_modifier(10) == 0
    assert calculate_stat_modifier(12) == 1
    assert calculate_stat_modifier(8) == -1
    assert calculate_stat_modifier(20) == 5
    assert calculate_stat_modifier(1) == -4


def test_skill_check():
    result = skill_check(5, 10)
    assert "roll" in result
    assert "success" in result
    assert "critical" in result
    assert "fumble" in result
    assert 1 <= result["roll"] <= 20


def test_combat_roll():
    result = combat_roll(14, 10)
    assert "roll" in result
    assert "damage" in result
    assert isinstance(result["damage"], int)


def test_races_defined():
    assert len(RACES) >= 8
    for race, bonuses in RACES.items():
        assert isinstance(bonuses, dict)


def test_classes_defined():
    assert len(CLASSES) >= 8
    for cls, data in CLASSES.items():
        assert "hp" in data
        assert "mp" in data
        assert "primary" in data
        assert "skills" in data


def test_genres():
    assert "fantasy" in GENRES
    assert len(GENRES) >= 8


def test_difficulties():
    assert "normal" in DIFFICULTIES
    assert len(DIFFICULTIES) >= 4
