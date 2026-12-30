"""The office with its new look switched on (T-029, docs/office-spec.md section 16).

The tests imported here are those of test_office_browser.py that depend on what is drawn or on where
things are. They run once more, unchanged, with FEATURE_NEW_LOOK on, in both engines.
"""
import pytest

from tests import test_office_browser as office_tests
from tests.test_browser import FOUND_VERSION, PLAYWRIGHT_VERSION, USABLE
from tests.test_office_browser import (  # noqa: F401  (collected here again, with the fixture below)
    Office, clean, sizes, whole_team, _spoken,
    test_journey_1_arriving_shows_the_whole_office_from_above, test_journey_2_looking_around_from_above,
    test_journey_3_entering_at_eye_level_and_looking_around, test_journey_4_walking_to_a_desk_round_whatever_is_in_the_way,
    test_journey_5_opening_a_figures_card_and_closing_it, test_journey_6_going_to_the_ceo_room_and_back,
    test_journey_7_the_list_of_everyone_in_the_ceo_room, test_journey_8_a_card_from_the_list_and_back_to_the_room,
    test_journey_9_changing_how_to_move_and_using_both_joysticks, test_journey_10_back_to_the_list_page,
    test_the_scene_draws_and_everyone_is_where_the_data_says, test_a_state_change_makes_a_figure_walk_and_arrive, test_a_refresh_does_not_send_somebody_who_is_walking_back_to_the_aisle,
    test_an_agent_that_goes_off_walks_out_and_is_removed, test_reduced_motion_is_honoured,
    test_o1_the_opening_view_shows_where_everyone_is, test_o2_labels_are_not_cropped_and_do_not_cover_each_other,
    test_o3_signs_are_upright_and_readable, test_u3_at_eye_level_signs_are_whole_capped_and_cover_nothing,
    test_u6_the_opening_view_frames_the_whole_plan, test_y3_the_zoom_stays_between_the_whole_plan_and_four_times_closer,
    test_from_above_a_finger_moves_the_plan_like_a_map_and_two_fingers_zoom,
    test_after_going_down_from_above_someone_is_in_view, test_a_tap_on_a_rooms_sign_goes_into_that_room,
    test_signs_and_labels_stay_clear_of_the_pages_own_buttons, test_the_scene_comes_back_after_the_3d_context_is_lost,
    test_what_stops_the_visitor_is_exactly_what_is_drawn,
    test_every_room_and_department_is_reached_from_the_entrance_with_the_walking_stick_alone,
    test_tap_to_walk_has_a_way_from_the_entrance_to_every_room_and_department,
    test_z2_after_visiting_any_employee_the_visitor_can_walk_away, test_z3_the_office_is_on_the_screen_without_touching_anything,
    test_z6_from_the_entrance_no_sign_hides_a_persons_head,
    test_names_stay_readable_with_a_crowd_on_a_break, test_somebody_on_a_break_is_named_when_the_visitor_comes_to_them,
    test_ids_that_are_words_of_the_language_itself_break_neither_page,
    test_the_budget_holds_for_the_whole_team, test_z2_after_visiting_anybody_of_the_whole_team_the_visitor_can_walk_away,
)
from tests.test_axe_browser import lang, test_no_fault_with_every_option_at_its_strongest  # noqa: F401
from tests.test_a11y_browser import (  # noqa: F401  (the menu and the view buttons, in the new look)
    test_after_many_turns_to_the_left_the_person_in_front_is_still_found, test_e1_at_four_times_zoom_every_button_can_be_reached, test_e7_no_tag_is_half_under_a_button,
    test_everything_at_its_strongest_cuts_and_covers_nothing, test_joysticks_chosen_in_the_first_question_are_there_at_once, test_late_and_stuck_people_always_have_a_tag,
    test_stop_motion_means_no_frame_in_between, test_tags_and_signs_grow_with_the_text_and_cover_nothing, test_the_view_buttons_lie_on_nothing_and_nothing_is_written_under_them,
    test_when_the_question_appears_the_buttons_are_fitted_again,
    test_with_a_notice_open_every_button_can_still_be_reached,
)

pytestmark = pytest.mark.skipif(not USABLE, reason=f"needs node and playwright {PLAYWRIGHT_VERSION} for Node (found: {FOUND_VERSION})")


@pytest.fixture(autouse=True)
def _new_look(monkeypatch):
    monkeypatch.setitem(office_tests.LOOK, "new", True)


def test_the_flag_really_chooses_the_look():
    for on, look in ((True, "new"), (False, "today")):
        with Office(feature_new_look=on) as office:
            result = office.run([{"goto": "/office"}, {"probe": "[window.__office.look(), performance.getEntriesByType('resource').some((r) => r.name.endsWith('/office-look.js'))]"}])
        assert result["probes"][0] == [look, on] and clean(result) == []


def test_the_ceo_view_is_the_same_wherever_the_visitor_comes_from():
    """It was framed through the longer lens of the view from above, for a visitor who came from there."""
    stood = []
    for steps in ([], [{"click": "#view-toggle", "wait": 1300}]):
        with Office() as office:
            stood.append(office.run([{"goto": "/office"}, *steps, {"click": "#ceo-go", "wait": 1300, "snap": "ceo"}], viewport="390x844")["snaps"]["ceo"]["visitor"])
    assert all(office_tests.near(stood[0][name], stood[1][name], 0.05) for name in ("x", "y", "z", "yaw", "pitch")), stood


def rgb(token):
    return [int(token[i:i + 2], 16) for i in (1, 3, 5)]


def luminance(colour):
    return office_tests.luminance("#{:02x}{:02x}{:02x}".format(*colour))


def ratio(one, two):
    a, b = sorted((luminance(one), luminance(two)), reverse=True)
    return (a + 0.05) / (b + 0.05)


# places in the room: open floor (two spots), then the top of the outer wall nearest to the visitor and its face: the south wall, or the east one on a phone
TONES = {"1280x800": "window.__office.tonesAt([[18.5, 0, 18.4], [11.5, 0, 13.5], [8, 1.2, 24, 1], [8, 0.6, 24.1, 1]])",
         "390x844": "window.__office.tonesAt([[18.5, 0, 18.4], [11.5, 0, 13.5], [30, 1.2, 12, 1], [30.1, 0.6, 12, 1]])"}


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_the_materials_come_out_as_the_spec_says_by_day(viewport):
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"probe": TONES[viewport]}], viewport=viewport)
    floor, other, cap, face = result["probes"][0]
    for patch in (floor, other):
        assert all(abs(seen - token) <= 20 for seen, token in zip(patch, rgb("#E9C894"))), patch      # 8% of 255
    assert ratio(cap, face) >= 4, (cap, face)
    assert max(face) - min(face) <= 24 and min(face) >= 200, face                         # off-white, not beige: the warm light is balanced
    assert result["snaps"]["start"]["pixels"]["top"] == office_tests.BG                    # the sky is still the page's --bg


@pytest.mark.parametrize("viewport", ["390x844", "1280x800"])
def test_the_evening_office_is_not_a_black_room(viewport):
    with Office() as office:
        result = office.run([{"goto": "/office", "snap": "start"}, {"probe": TONES[viewport]}], viewport=viewport, SCHEME="dark")
    floor, other, cap, face = result["probes"][0]
    assert min(luminance(floor), luminance(other)) >= luminance(rgb("#3A2816")), (floor, other)
    assert luminance(face) >= luminance(rgb("#A89E8C")), face
    assert ratio(cap, face) >= 4, (cap, face)


@sizes
def test_the_new_look_draws_in_far_fewer_calls_than_the_budget(extra):
    with Office(**whole_team(extra)) as office:
        stats = office.run([{"goto": "/office", "snap": "start"}])["snaps"]["start"]["stats"]
    print(f"\nNEW LOOK +{extra}: triangles={stats['triangles']} calls={stats['calls']}")
    assert stats["calls"] <= 100 and stats["triangles"] <= 30000, stats
