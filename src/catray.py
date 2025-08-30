import interp as cat
from pyray import *
import pyray
from typing import *
from dataclasses import dataclass

states = {}
window_has_started = False

def filter_dict(d, keys):
	return {k: v for k, v in d.items() if k in keys}

def load_state(c, s, a, o):
	global states

	name, clazz = a

	if not name in states:
		states[name] = clazz.create(c, s, [])
		if not window_has_started:
			raise CatenaRuntimeError("cannot initialize state before window. blame raylib.")
		states[name]['setup'](c, s, [], states[name])

def switch_to_state(c, s, a, o):
	global states, current_state

	args = cat.validate_args(a, [str])
	name, = a

	current_state = states[name]

	if not 'setup' in current_state or \
	   not 'loop'  in current_state:
		raise cat.CatenaRuntimeError("a 'setup' and 'loop' method for states is required")

def window_init(c, s, a, o):
	global window_has_started

	init_window(a[0].x, a[0].y, "default catpaint window")
	set_target_fps(30)

	window_has_started = True

def window_start(c, s, a, o):
	switch_to_state(c, s, a, o)

	while not window_should_close():
		begin_drawing()
		current_state['loop'](c, s, [], current_state)
		end_drawing()

@dataclass
class Vec2():
	x: int
	y: int

@dataclass
class Rectangle():
	position: Vec2
	size:     Vec2

	def fill(self, color):
		fill_rectangle(self.position.x,
		               self.position.y,
		               self.size.x,
		               self.size.y,
		               color)

class Color():
	def __init__(self, r, g = None, b = None, a = None):
		if g is None:
			self.r = r
			self.g = r
			self.b = r
		else:
			self.r = r
			self.g = g
			self.b = b or 0
		self.a = a or 255
	
	def tuplize(s):
		return (s.r,s.g,s.b,s.a)

class ShapeWrapper(BaseWrapper):
	
	x     = cat.VirtualFunction(lambda object: object.position.x)
	y     = cat.VirtualFunction(lambda object: object.position.y)
	x__eq = cat.EmulatedFunction(lambda c, s, a, o: (o.position.x := s.pop()))
	y__eq = cat.EmulatedFunction(lambda c, s, a, o: (o.position.y := s.pop()))

class RectangleWrapper(ShapeWrapper):
	w = cat.VirtualFunction(lambda object: object.size.x)
	h = cat.VirtualFunction(lambda object: object.size.y)

def init_ct_module():
	cat.method_wrappers[Rectangle] = RectangleWrapper

	mod = {
		'color':     cat.EmulatedFunction(lambda c, s, a, o: s.push(Color(*a)),     [int, Optional[int], Optional[int], Optional[int]]),
		'vec2':      cat.EmulatedFunction(lambda c, s, a, o: s.push(Vec2(*a)),      [int, int]),
		'rectangle': cat.EmulatedFunction(lambda c, s, a, o: s.push(Rectangle(*a)), [Vec2, Vec2]),

		'window': {
			'loadstate': cat.EmulatedFunction(load_state,   [str, cat.CatenaClass]),
			'init':      cat.EmulatedFunction(window_init,  [Vec2]),
			'start':     cat.EmulatedFunction(window_start, [str]),

			'clear':     cat.EmulatedFunction(lambda c, s, a, o: clear_background(a[0].tuplize()), [Color])
		}
	}

	for k, v in pyray.__dict__.items():
		if type(v) is tuple and len(v) == 4:
			mod[k] = Color(*v)

	return mod
