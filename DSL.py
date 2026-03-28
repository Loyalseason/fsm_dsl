"""
FSM-DSL: Finite State Machine Interpreter using textX
CS5212 Programming Languages - Group 1
"""

# pip install textx graphviz

import os
import time
from textx import metamodel_from_str
from graphviz import Digraph

FSM_GRAMMAR = r"""
Model:
    'machine' name=ID
    'states:' states+=State[',']
    'transitions:' transitions+=Transition[',']
    ('initial:' initial=[State])?
;

State:
    name=ID
    ('actions:' '{' actions+=Action[','] '}')?
;

Action:
    (entry?='entry' | exit?='exit' | do?='do') ':' value=STRING
;

Transition:
    from_state=[State] '->' to_state=[State]
    ('on' event=ID)?
    ('if' condition=STRING)?
    ('action' action=STRING)?
;
"""


class FSMInterpreter:

    def __init__(self):
        self.metamodel = metamodel_from_str(FSM_GRAMMAR)
        self.model = None
        self.current_state = None
        self.history = []

    def load(self, source, from_file=False):
        try:
            if from_file:
                self.model = self.metamodel.model_from_file(source)
            else:
                self.model = self.metamodel.model_from_str(source)
            self.current_state = None
            self.history = []
            return True
        except Exception as e:
            print(f"Parse error: {e}")
            return False

    def validate(self):
        if not self.model:
            return False
        errors = []
        state_names = {s.name for s in self.model.states}
        if not self.model.initial:
            errors.append("No initial state declared.")
        for t in self.model.transitions:
            if t.from_state.name not in state_names:
                errors.append(f"Unknown state '{t.from_state.name}' in transition.")
            if t.to_state.name not in state_names:
                errors.append(f"Unknown state '{t.to_state.name}' in transition.")
        for e in errors:
            print(f"Validation error: {e}")
        return len(errors) == 0

    def visualize(self, filename='fsm'):
        if not self.model:
            return
        dot = Digraph(name=self.model.name)
        dot.attr(rankdir='LR', size='10,6', fontname='Helvetica')
        dot.attr('node', fontname='Helvetica')
        dot.attr('edge', fontname='Helvetica', fontsize='10')

        if self.model.initial:
            dot.node('__start__', '', shape='point', width='0.2')
            dot.edge('__start__', self.model.initial.name)

        for state in self.model.states:
            is_initial = self.model.initial and state.name == self.model.initial.name
            lines = [state.name]
            for a in getattr(state, 'actions', []):
                kind = 'entry' if a.entry else ('exit' if a.exit else 'do')
                lines.append(f"{kind}: {a.value}")
            dot.node(state.name, label='\n'.join(lines),
                     shape='doublecircle' if is_initial else 'circle',
                     style='filled', fillcolor='#ddeeff' if is_initial else '#ffffff')

        for t in self.model.transitions:
            parts = []
            if t.event:     parts.append(t.event)
            if t.condition: parts.append(f"[{t.condition}]")
            if t.action:    parts.append(f"/ {t.action}")
            dot.edge(t.from_state.name, t.to_state.name, label=' '.join(parts))

        path = dot.render(filename, format='png', cleanup=True)
        print(f"Diagram: {path}")

    def _find_transition(self, state, event):
        for t in self.model.transitions:
            if t.from_state.name == state.name and t.event == event:
                return t
        return None

    def _run_actions(self, state, action_type):
        for a in getattr(state, 'actions', []):
            active = (action_type == 'entry' and a.entry) or \
                     (action_type == 'exit'  and a.exit)  or \
                     (action_type == 'do'    and a.do)
            if active:
                print(f"  [{action_type}] {a.value}")

    def execute(self, events):
        if not self.model or not self.model.initial:
            print("Model not initialized.")
            return None

        self.current_state = self.model.initial
        self.history = [self.current_state.name]
        self._run_actions(self.current_state, 'entry')

        for event in events:
            t = self._find_transition(self.current_state, event)
            if t:
                self._run_actions(self.current_state, 'exit')
                if t.action:
                    print(f"  action: {t.action}")
                self.current_state = t.to_state
                self.history.append(self.current_state.name)
                self._run_actions(self.current_state, 'entry')
            else:
                print(f"  No transition on '{event}' from '{self.current_state.name}'")

        print(f"Path: {' -> '.join(self.history)}")
        return self.current_state

    def reachable_states(self):
        if not self.model or not self.model.initial:
            return set()
        visited, queue = set(), [self.model.initial.name]
        while queue:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)
            for t in self.model.transitions:
                if t.from_state.name == current and t.to_state.name not in visited:
                    queue.append(t.to_state.name)
        return visited

    def unreachable_states(self):
        if not self.model:
            return set()
        all_states = {s.name for s in self.model.states}
        return all_states - self.reachable_states()


# ─────────────────────────────────────────────
# DSL Models  (states and transitions separated by commas)
# ─────────────────────────────────────────────

TURNSTILE = """
machine Turnstile
states: Locked, Unlocked
transitions:
    Locked   -> Unlocked on coin,
    Unlocked -> Locked   on pass,
    Locked   -> Locked   on push,
    Unlocked -> Unlocked on coin
initial: Locked
"""

TRAFFIC_LIGHT = """
machine TrafficLight
states: Red, Green, Yellow
transitions:
    Red    -> Green  on timer,
    Green  -> Yellow on timer,
    Yellow -> Red    on timer
initial: Red
"""

DOOR = """
machine DoorController
states:
    Closed actions: { entry: "Engage deadbolt", exit: "Disengage deadbolt" },
    Open   actions: { entry: "Activate sensor",  exit: "Deactivate sensor" }
transitions:
    Closed -> Open   on open  action "Log: door opened",
    Open   -> Closed on close action "Log: door closed"
initial: Closed
"""

VENDING = """
machine VendingMachine
states:
    Idle       actions: { entry: "Display: Insert coin" },
    Selecting  actions: { entry: "Display: Choose item" },
    Dispensing actions: { entry: "Dispense item", exit: "Update inventory" }
transitions:
    Idle       -> Selecting  on insert_coin,
    Selecting  -> Dispensing on confirm if "item_available" action "Prepare item",
    Selecting  -> Idle       on cancel  action "Return coin",
    Dispensing -> Idle       on complete
initial: Idle
"""

TCP = """
machine TCPConnection
states: CLOSED, LISTEN, SYN_SENT, SYN_RECEIVED, ESTABLISHED, FIN_WAIT, TIME_WAIT
transitions:
    CLOSED       -> LISTEN       on passive_open,
    CLOSED       -> SYN_SENT     on active_open  action "Send SYN",
    LISTEN       -> SYN_RECEIVED on syn          action "Send SYN-ACK",
    SYN_SENT     -> ESTABLISHED  on syn_ack      action "Send ACK",
    SYN_RECEIVED -> ESTABLISHED  on ack,
    ESTABLISHED  -> FIN_WAIT     on close        action "Send FIN",
    FIN_WAIT     -> TIME_WAIT    on fin          action "Send ACK",
    TIME_WAIT    -> CLOSED       on timeout
initial: CLOSED
"""

ELEVATOR = """
machine Elevator
states:
    Idle      actions: { entry: "Close doors" },
    Moving    actions: { entry: "Start motor", exit: "Stop motor" },
    DoorsOpen actions: { entry: "Open doors",  exit: "Close doors" }
transitions:
    Idle      -> Moving    on call_floor,
    Moving    -> DoorsOpen on arrive,
    DoorsOpen -> Idle      on timeout,
    DoorsOpen -> Moving    on call_floor
initial: Idle
"""


# ─────────────────────────────────────────────
# Scenarios
# ─────────────────────────────────────────────

if __name__ == '__main__':

    fsm = FSMInterpreter()

    print("=== Turnstile ===")
    fsm.load(TURNSTILE)
    fsm.validate()
    fsm.visualize('turnstile')
    fsm.execute(['coin', 'pass', 'coin', 'coin', 'pass'])
    print()

    print("=== Traffic Light ===")
    fsm.load(TRAFFIC_LIGHT)
    fsm.visualize('traffic_light')
    fsm.execute(['timer'] * 6)
    print()

    print("=== Door Controller ===")
    fsm.load(DOOR)
    fsm.visualize('door')
    fsm.execute(['open', 'close', 'open', 'close'])
    print()

    print("=== Vending Machine ===")
    fsm.load(VENDING)
    fsm.visualize('vending_machine')
    fsm.execute(['insert_coin', 'confirm', 'complete'])
    fsm.execute(['insert_coin', 'cancel'])
    print()

    print("=== TCP Connection ===")
    fsm.load(TCP)
    fsm.visualize('tcp_connection')
    fsm.execute(['active_open', 'syn_ack', 'ack', 'close', 'fin', 'timeout'])
    print()

    print("=== Elevator (from file) ===")
    with open('elevator.sm', 'w') as f:
        f.write(ELEVATOR)
    fsm.load('elevator.sm', from_file=True)
    fsm.visualize('elevator')
    fsm.execute(['call_floor', 'arrive', 'timeout', 'call_floor', 'arrive', 'timeout'])
    print()

    print("=== Reachability Analysis ===")
    PARTIAL = """
machine PartialMachine
states: Start, Middle, End, Orphan
transitions:
    Start  -> Middle on go,
    Middle -> End    on done
initial: Start
"""
    fsm.load(PARTIAL)
    print(f"Reachable   : {fsm.reachable_states()}")
    print(f"Unreachable : {fsm.unreachable_states()}")
    print()

    print("=== Error: unknown event ===")
    fsm.load(TURNSTILE)
    fsm.execute(['coin', 'fly', 'pass'])
    print()

    print("=== Performance Benchmark ===")
    fsm.load(TRAFFIC_LIGHT)
    print(f"{'Events':>10}  {'Time (s)':>10}  {'Events/s':>12}")
    for n in [1_000, 10_000, 100_000]:
        t0 = time.perf_counter()
        fsm.execute(['timer'] * n)
        elapsed = time.perf_counter() - t0
        print(f"{n:>10,}  {elapsed:>10.4f}  {n/elapsed:>12,.0f}")