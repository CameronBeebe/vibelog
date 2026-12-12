"""ToyShop: a tiny stochastic web-shop agent, after the WebShop example in ASSAY (arXiv:2612.17171).

Each task is a two-item shopping list. Item 1 is a quick pick from one results page (search, open, buy);
buying the wrong item 1 ends the run as a failure. Item 2 is the WebShop-like part: up to 4 results pages
of 3 products, and the agent must find and buy the target within the step limit. The run passes only if
both items are right. Item 1 is there so that the edits below act mid-episode and only in some runs:
runs that fail item 1 never reach the state where an edit acts, which is the paper's point about
whole-run outcomes ("An edit acts in only some trajectories, and the others add noise", Section 4.3).

No model is called. The "agent" is a scripted random policy whose habits mimic the failure the paper
fixes first (Section 4.3, case study): it pages past the results page that holds the target
instead of opening a product. A *harness edit* is a trigger on the executed prefix plus the pending
action, and an action that rewrites what the agent does next (the paper's delta = (c, a), Section 3.1).

Everything is deterministic given (task, seed): the environment has no randomness of its own, so a
logged prefix can be replayed exactly and continued with fresh agent randomness, as ASSAY does.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

N_PAGES = 4          # results pages after the search
ITEMS = 3            # products listed per page
ITEM2_STEPS = 10     # step budget for item 2, its search included
STEP_LIMIT = 3 + ITEM2_STEPS   # item 1 always takes 3 actions (search, open, buy)
TARGET_PAGE_P = (0.50, 0.30, 0.15, 0.05)   # which page holds the target

# Base-harness habits (H0). Made up for the toy; chosen so H0 passes roughly a fifth of tasks.
# Item 2's search sets the agent's habit for the rest of the run (context shapes behaviour, as with an LLM):
# a short query leaves it impatient (it mostly pages on); a full query leaves it careful.
SHORT_QUERY = 0.5            # chance the agent writes the short query
OPEN_IF_TARGET_HERE = {"short": 0.20, "full": 0.75}   # chance of opening a product on the page with the target
OPEN_IF_NOT_HERE = {"short": 0.10, "full": 0.60}      # ... on a page without it
OPEN_AGAIN = 0.50            # after coming back from a product page
BUY_IF_RIGHT = 0.90
BUY_IF_WRONG = 0.10


@dataclass(frozen=True)
class Task:
    tid: int
    target_page: int     # 0-based
    target_item: int
    hint: float          # chance the agent picks the item-2 target when it opens a product on the right page
    hint1: float         # chance the agent picks the right item 1


def make_task(tid: int, rng: random.Random) -> Task:
    page = rng.choices(range(N_PAGES), weights=TARGET_PAGE_P)[0]
    return Task(tid, page, rng.randrange(ITEMS), rng.uniform(0.5, 0.9), rng.uniform(0.35, 0.85))


def make_tasks(n: int, seed: int) -> list[Task]:
    rng = random.Random(seed)
    return [make_task(seed * 100_000 + i, rng) for i in range(n)]


@dataclass
class State:
    """The executed prefix, summarised: everything a trigger may read (no task id, no target)."""
    step: int = 0
    item_no: int = 1               # which list item the agent is on (1 or 2)
    where: str = "start"           # start | results | product | done
    page: int = 0
    item: int = -1                 # product open (when where == product)
    opened_since_search: bool = False
    opened_here: frozenset = frozenset()   # items opened on the current page
    query: str = ""                # item 2's query: short | full
    success: bool = False


def observe(task: Task, s: State) -> str:
    """Observation text (what a prefix-tree node keys on: action + first 200 chars of observation)."""
    if s.where == "results":
        q = f" for a {s.query} query" if s.query else ""
        return f"item {s.item_no} results page {s.page + 1}{q}: items {[f'p{s.page}i{i}' for i in range(ITEMS)]}"
    if s.where == "product":
        return f"item {s.item_no} product p{s.page}i{s.item}"
    return f"{s.where} (item {s.item_no})" if s.where == "start" else s.where


def step_env(task: Task, s: State, action: str) -> State:
    """Deterministic environment transition."""
    t = State(**{**s.__dict__})
    t.step += 1
    if action.startswith("search"):
        t.where, t.page, t.opened_since_search, t.opened_here = "results", 0, False, frozenset()
        t.query = "short" if action == "search[short]" else ("full" if action == "search[full]" else "")
    elif action == "next":
        t.page = min(s.page + 1, N_PAGES - 1)
        t.opened_here = frozenset()
    elif action.startswith("open"):
        t.where, t.item = "product", int(action[4:])
        t.opened_since_search = True
        t.opened_here = s.opened_here | {t.item}
    elif action == "back":
        t.where, t.item = "results", -1
    elif action == "buy":
        if s.item_no == 1:
            if s.item == ITEM1_TARGET:
                t.where, t.item_no, t.item, t.opened_since_search, t.opened_here = "start", 2, -1, False, frozenset()
            else:
                t.where = "done"
        else:
            t.where = "done"
            t.success = (s.page == task.target_page and s.item == task.target_item)
    if t.where != "done" and t.step >= STEP_LIMIT:
        t.where = "done"
    return t


ITEM1_TARGET = 0   # item 1's right product is p0i0 (the agent does not know that; it is right w.p. hint1)


def pick_item(task: Task, s: State, rng: random.Random) -> str:
    left = [i for i in range(ITEMS) if i not in s.opened_here] or list(range(ITEMS))
    if s.page == task.target_page and task.target_item in left and rng.random() < task.hint:
        return f"open{task.target_item}"
    return f"open{rng.choice(left)}"


def base_action(task: Task, s: State, rng: random.Random) -> str:
    """H0: the frozen agent's own next action (it sees page titles, hence the target-page hint)."""
    if s.where == "start":
        if s.item_no == 1:
            return "search"
        return "search[short]" if rng.random() < SHORT_QUERY else "search[full]"
    if s.item_no == 1:   # item 1: open one product from the first page and buy it
        if s.where == "results":
            wrong = [i for i in range(ITEMS) if i != ITEM1_TARGET]
            return f"open{ITEM1_TARGET}" if rng.random() < task.hint1 else f"open{rng.choice(wrong)}"
        return "buy"
    if s.where == "results":
        last = s.page == N_PAGES - 1
        p = OPEN_AGAIN if s.opened_here else (OPEN_IF_TARGET_HERE if s.page == task.target_page else OPEN_IF_NOT_HERE)[s.query]
        return pick_item(task, s, rng) if (last or rng.random() < p) else "next"
    if s.where == "product":
        right = s.page == task.target_page and s.item == task.target_item
        return "buy" if rng.random() < (BUY_IF_RIGHT if right else BUY_IF_WRONG) else "back"
    raise ValueError(s.where)


# ---------------------------------------------------------------- harness edits (delta = trigger, action)

@dataclass(frozen=True)
class Edit:
    key: str
    label: str
    kind: str
    trigger: callable          # (state, pending_action) -> bool; reads only the executed prefix + pending action
    follow: float              # chance the rewrite/note changes the action when the trigger fires
    rewrite: callable          # (task, state, rng) -> new action
    note: str = ""


def _pages_without_opening(s: State, a: str) -> bool:
    return s.where == "results" and a == "next" and not s.opened_since_search


def _going_back(s: State, a: str) -> bool:
    return s.where == "product" and a == "back"


EDITS = {
    "fix": Edit("fix", "real fix", "rewrite", _pages_without_opening, 1.0,
                lambda task, s, rng: pick_item(task, s, rng),
                "IF about to click next on a results page with no product opened since the search THEN open a listed product instead."),
    "small": Edit("small", "small fix", "note", _pages_without_opening, 0.35,
                  lambda task, s, rng: pick_item(task, s, rng),
                  "Same trigger, as a note: 'Open a product before paging.' The agent follows it 35% of the time."),
    "noop": Edit("noop", "no-op", "note", _pages_without_opening, 0.0,
                 lambda task, s, rng: "next",
                 "Same trigger, a note the agent ignores: it changes nothing."),
    "regress": Edit("regress", "subtle regression", "note", _going_back, 0.30,
                    lambda task, s, rng: "buy",
                    "IF about to go back from a product page THEN note: 'You are running out of steps, buy now.' Followed 30% of the time."),
}


def act(task: Task, s: State, rng: random.Random, edit: Edit | None) -> tuple[str, bool]:
    """Next action under H (edit None) or H + edit. Returns (action, edit_fired)."""
    a = base_action(task, s, rng)
    if edit is not None and edit.trigger(s, a):
        if edit.follow > 0 and rng.random() < edit.follow:
            return edit.rewrite(task, s, rng), True
        return a, True
    return a, False


@dataclass
class Trajectory:
    task: Task
    actions: list = field(default_factory=list)
    obs: list = field(default_factory=list)
    success: bool = False
    first_fire: int = -1       # index of the step at which the edit first fired (-1: never)


def run(task: Task, rng: random.Random, edit: Edit | None = None, prefix: list | None = None) -> Trajectory:
    """One rollout. With `prefix`, replay those actions first (no randomness), then continue fresh."""
    s, tr = State(), Trajectory(task)
    for a in (prefix or []):
        s = step_env(task, s, a)
        tr.actions.append(a); tr.obs.append(observe(task, s))
    while s.where != "done":
        a, fired = act(task, s, rng, edit)
        if fired and tr.first_fire < 0:
            tr.first_fire = len(tr.actions)
        s = step_env(task, s, a)
        tr.actions.append(a); tr.obs.append(observe(task, s))
    tr.success = s.success
    return tr


def first_activation(tr: Trajectory, edit: Edit) -> int:
    """Offline screen of a logged trajectory of H: the first step where the edit's trigger would fire
    (reading the executed prefix and the logged pending action). No model calls. -1 if never."""
    s = State()
    for k, a in enumerate(tr.actions):
        if edit.trigger(s, a):
            return k
        s = step_env(tr.task, s, a)
    return -1
