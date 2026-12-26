import pytest

import game as g


class Silent:
    def play(self, name):
        pass


@pytest.fixture(autouse=True)
def no_disk_writes(monkeypatch):
    monkeypatch.setattr(g, "save_high_score", lambda *a, **k: None)


def new_game():
    game = g.Game(Silent())
    game.next_spawn = 999          # no random spawns during tests
    return game


def place(game, x, y, bomb=False):
    obj = g.GameObject(bomb)
    obj.x, obj.y, obj.vx, obj.vy = x, y, 0, 0
    game.objects.append(obj)
    return obj


def test_distance_to_segment():
    assert g.point_to_segment_distance(5, 3, 0, 0, 10, 0) == 3
    assert g.point_to_segment_distance(13, 4, 0, 0, 10, 0) == 5
    assert g.point_to_segment_distance(3, 4, 0, 0, 0, 0) == 5


def test_fast_swipe_cuts_fruit():
    game = new_game()
    fruit = place(game, 600, 300)
    game.step(0.03, (500, 300))
    game.step(0.03, (700, 300))
    assert fruit.is_cut and game.score == 1


def test_slow_finger_does_not_cut():
    game = new_game()
    fruit = place(game, 600, 300)
    for x in range(560, 640, 5):
        game.step(0.03, (x, 300))
    assert not fruit.is_cut


def test_no_cut_across_a_long_tracking_gap():
    game = new_game()
    fruit = place(game, 600, 300)
    game.step(0.03, (100, 300))
    for _ in range(10):
        game.step(0.03, None)
    game.step(0.03, (1100, 300))
    assert not fruit.is_cut


def test_bomb_ends_game():
    game = new_game()
    place(game, 600, 300, bomb=True)
    game.step(0.03, (500, 300))
    game.step(0.03, (700, 300))
    assert game.over


def test_dropped_fruit_costs_a_life():
    game = new_game()
    fruit = place(game, 600, g.HEIGHT + 200)
    fruit.vy = 5
    game.step(0.03, None)
    assert game.lives == g.START_LIVES - 1


def test_physics_is_independent_of_frame_rate():
    slow, fast = g.GameObject(), g.GameObject()
    fast.x, fast.y, fast.vx, fast.vy = slow.x, slow.y, slow.vx, slow.vy
    slow.update(2)
    fast.update(1)
    fast.update(1)
    assert (fast.x, fast.y) == pytest.approx((slow.x, slow.y))


def test_high_score_round_trip(tmp_path, monkeypatch):
    monkeypatch.undo()
    path = tmp_path / "hs.txt"
    assert g.load_high_score(path) == 0
    g.save_high_score(42, path)
    assert g.load_high_score(path) == 42
