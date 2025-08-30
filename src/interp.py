from dataclasses import dataclass
from typing import *
from pprint import pprint

# ENVIRONMENT

class CatenaRuntimeError(Exception):
 	pass

class CatenaBreak(Exception):
	def should_break(self):
		self.count -= 1
		if self.count > 1:
			raise
		else:
			return True
	
	def __init__(self, count):
		super().__init__(f"{count} times")
		if type(count) is not int:
			raise TypeError("expected int as count for break")
		self.count = count

class CatenaContinue(Exception):
	pass

class ScopeStack():
	stack = [{}]
	
	def set(self, key, value):
		self.stack[-1][key] = value
	
	def get(self, key):
		for scope in self.stack[::-1]:
			if key in scope:
				return scope[key]
		raise KeyError("symbol not found anywhere in the scope")
	
	def add_layer(self):
		self.stack.append({})

	def discard_layer(self):
		assert len(self.stack) > 1
		return self.stack.pop()

class Stack():
	stack = []

	def pop(self):
		# print(f"{self.stack} -> {self.stack[:-1]}")
		if len(self.stack) < 1:
			raise CatenaRuntimeError("pop from empty stack")
		return self.stack.pop()
	
	def push(self, value):
		# print("PUSH", value)
		self.stack.append(value)
	
	def peek(self):
		return None if len(self.stack) < 1 else self.stack[-1]

@dataclass
class Word:
	pass

@dataclass
class Command:
	pass

@dataclass
class Statement:
	commands: List[Command]

	def eval(self, scope, stack):
		for command in self.commands:
			command.eval(scope, stack)

@dataclass
class Expression:
	commands: List[Command]

	def eval(self, scope, stack):
		for command in self.commands:
			command.eval(scope, stack)
		result = stack.pop()
		if type(result) is Expression:
			result = result.eval(scope, stack)
		return result

# FUNCTIONS

class Function():
	def __call__(self, scope, stack, args, object):
		pass

@dataclass
class CatenaFunction(Function):
	body: Statement
	args: List[str]
	def __call__(self, scope, stack, args, object):
		# object is the dictionary that the function
		# was called from; when the function is called
		# from a global content, it is None.

		# add arguments to new scope
		scope.add_layer()

		model = [(Optional if arg[0] == '?' else Required)[Any] for arg in self.args]
		args = validate_args(args, model)
		for i, arg in enumerate(args):
			scope.set(self.args[i].lstrip('?'), arg)

		scope.set("this", object)
		
		self.body.eval(scope, stack)

		scope.discard_layer()

@dataclass
class EmulatedFunction(Function):
	body: Callable
	schema: Optional[List] = None
	def __call__(self, scope, stack, args, object):
		if self.schema:
			args = validate_args(args, self.schema)
		self.body(scope, stack, tuple(args), object)

class VirtualFunction(EmulatedFunction):
	def __call__(self, object, *args):
		return self.body(object, *args)
	# this only exists to indicate the function is called differently
	# specifically using the value on top of the stack as the object,
	# and using the value returned as the result to be put on top of the stack.
	pass

@dataclass
class FunctionDefine:
	name: List[str]
	args: List[str]
	body: Statement

	def eval(self, scope, stack):
		scope.set(self.name, CatenaFunction(self.body, self.args))


class BaseWrapper:
	eq       = lambda object, other:           object == other
	nil__q   = lambda object:                  object is not None
	fallback = lambda object, fallback = None: object if object is not None else fallback

	to_i    = lambda object: int(object)
	to_f    = lambda object: float(object)
	to_s    = lambda object: str(object)

class IntWrapper(BaseWrapper):
	_add    = lambda object, other: object + other
	_sub    = lambda object, other: object - other
	_mul    = lambda object, other: object * other
	_div    = lambda object, other: object / other
	_mod    = lambda object, other: object % other
	square  = lambda object:        object ** 2
	cube    = lambda object:        object ** 3

	lt      = lambda object, other: object < other
	le      = lambda object, other: object <= other
	gt      = lambda object, other: object > other
	ge      = lambda object, other: object >= other
	between = lambda object, l, u:  l <= object <= u

class FloatWrapper(IntWrapper):
	pass

class IterableWrapper(BaseWrapper):
	def _each(c, S, a, o):
		for e in o:
			S.push(e)
			a[0].eval(c, S)

	def _map(c, S, a, o):
		o2 = []
		for e in o:
			S.push()

	each = EmulatedFunction(_each)
	map  = EmulatedFunction(_map)
	to_l = VirtualFunction(lambda object: list(object))

class SequenceWrapper(IterableWrapper):
	def _replace(c, S, a, o):
		o[a[0]] = S.pop()

	empty__q = lambda object: len(object) == 0
	at       = lambda array, index: array[index] if index < len(array) else None
	replace  = EmulatedFunction(_replace, [int])
	size     = lambda array: len(array) 

class StringWrapper(SequenceWrapper):
	format   = lambda object, *args: object % args

class ListWrapper(IterableWrapper):
	push = EmulatedFunction(lambda c, S, a, o: o.append(S.pop()))
	pop  = EmulatedFunction(lambda c, S, a, o: S.push(o.pop()))
	_mul = VirtualFunction(lambda object, other: object * other)

method_wrappers = {
	int:   IntWrapper,
	float: FloatWrapper,
	str:   StringWrapper,
	range: SequenceWrapper,
	list:  ListWrapper,
}

@dataclass
class Identifier:
	root: str
	children: List[str]

	def fullpath(self):
		return f"{self.root}{''.join([f".{c}" for c in self.children])}"

	def get(self, scope, stack):
		# try obtaining the value in the current class
		object = None

		try:
			# try obtaining the value in the var scope
			value = scope.get(self.root)
			if len(self.children) > 0:
				stack.push(value)
				object = value
				value, new_object = Identifier(self.children[0], self.children[1:]).get(scope, stack)
				object = new_object or object
			
		except (KeyError, TypeError):
			# print("nope")
			value = stack.peek()
			object = value
			# print(type(value))
			if type(value) in method_wrappers:
				wrapper = method_wrappers[type(value)]
				# value = self.VIRTUAL_METHODS[type(value)][self.root]
			else:
				wrapper = BaseWrapper

			methodname = self.root.replace('+', '_add') \
									.replace('-', '_sub') \
									.replace('*', '_mul') \
									.replace('/', '_div') \
									.replace('%', '_mod') \
									.replace('?', '__q') \
									.replace('!', '__x')
			methods = [method for method in dir(wrapper) if callable(getattr(wrapper, method)) and not method.startswith("__")]
			# print(methodname, methods)
			if methodname in methods:
				value = getattr(wrapper, methodname)
				if type(value) == EmulatedFunction:
					stack.pop()
					pass
				else:
					value = VirtualFunction(value)
					# value = stack.pop()
			elif type(value) is dict:
				value = stack.pop()
				object = value
				value = value[self.root]
				for child in self.children:
					value = value[child]
			else:
				raise CatenaRuntimeError(f"inexistent method {self.fullpath()}")
	
		return (value, object)

	def set(self, scope, stack, value):
		if self.children:
			ident = Identifier(self.root, self.children[:-1])
			key, _ = ident.get(scope, stack)
			key[self.children[-1]] = value
		else:
			# try setting the value in the var scope
			# if (key := stack.peek() and type(key) == dict):
			# 	if self.root in key:
			# 		key[self.root] = value
			# 		return
			scope.set(self.root, value)


@dataclass
class VarSet:
	ident: Identifier

	def eval(self, scope, stack):
		self.ident.set(scope, stack, stack.pop())

@dataclass
class CatenaClass():
	methods: Dict[str, Function]
	def create(self, scope, stack, args):
		object = self.methods
		if 'new!' in object:
			object['new!'](scope, stack, args, object)
		object['typeof'] = self
		return object

@dataclass
class CatenaClassDefine():
	name: str
	body: Statement

	def extend(self, scope, stack, args, _):
		parent = args[0]
		if type(parent) is not CatenaClass:
			raise CatenaRuntimeError("expected class for extend")
		scope.stack[-1].update(parent.methods)

	def eval(self, scope, stack):
		scope.add_layer()
		scope.set('extend', EmulatedFunction(self.extend))
		self.body.eval(scope, stack)
		methods = scope.discard_layer()
		if methods['extend'] is not self.extend: del methods['extend']
		scope.set(self.name, CatenaClass(methods))

@dataclass
class CommandIf(Command):
	# tuple of condition and result
	# 'else' is notated with condition True
	combinations: Tuple[Expression, Statement]

	def eval(self, scope, stack):
		for cond, body in self.combinations:
			if cond.eval(scope, stack):
				body.eval(scope, stack)
				break

@dataclass
class CommandWhile(Command):
	condition: Expression
	loop: Statement

	def eval(self, scope, stack):
		while self.condition.eval(scope, stack):
			try:
				self.loop.eval(scope, stack)
			except CatenaContinue:
				pass
			except CatenaBreak as br:
				if br.should_break():
					break

@dataclass
class CommandRegular(Command):
	subject: Any
	args: List

	def eval(self, scope, stack):
		subject = self.subject
		args = self.args

		args = [arg.eval(scope, stack)    if type(arg) is Expression else arg for arg in args]
		args = [ arg.get(scope, stack)[0] if type(arg) is Identifier else arg for arg in args]
		
		if type(subject) == Expression:
			# print("is an exp")
			subject = subject.eval(scope, stack)
		
		if type(subject) == Identifier:
			subject, other = subject.get(scope, stack)
			# print("ide", subject, other)

		match subject:
			case CatenaClass():
				stack.push(subject.create(scope, stack, args))
				# print(stack.stack)
			
			case VirtualFunction():
				object = stack.pop()
				result = subject(object, *args)
				if result is not None:
					stack.push(result)

			case EmulatedFunction() | CatenaFunction():
				# print("oteher is", other)
				try:
					subject(scope, stack, args, other)
				except CatenaBreak as br:
					if br.should_break():
						pass
			
			case _:
				# print("# other thing", subject)
				stack.push(subject)

@dataclass
class CommandPush(Command):
	subject: Any

	def eval(self, scope, stack):
		subject = self.subject
		if type(subject) is Expression:
			subject = subject.eval(scope, stack)
		stack.push(subject)

def isoptional(hint):
	if hasattr(hint, '__origin__') and hasattr(hint, '__args__'):
		return hint.__origin__ is Union and hint.__args__[1] is type(None)
	else:
		return False

def truetype(hint):
	if hasattr(hint, '__origin__') and hasattr(hint, '__args__'):
		if isoptional(hint) or hint.__origin__ == Required:
			return hint.__args__[0]
	else:
		return hint

def validate_args(args, model: List[Type]):
	arg_list = []
	reached_opt_args = False
	no_args      = len(model)
	no_optionals = len([t for t in model if isoptional(t)])

	for i, hint in enumerate(model):
		if isoptional(hint):
			reached_opt_args = True
		elif reached_opt_args:
			raise CatenaRuntimeError("invalid positional argument in the middle of optional arguments")
		
		try:
			hint = truetype(hint)
			arg = args[i]
			if not (hint is Any or type(arg) is hint):
				raise CatenaRuntimeError(f"expected type {hint.__name__} for argument {i+1}, got {type(arg).__name__}")
			arg_list.append(arg)
		except IndexError:
			if reached_opt_args:
				arg_list.append(None)
			elif no_optionals == 0:
				raise CatenaRuntimeError(f"expected {no_args} args, got {len(args)}")
			else:
				raise CatenaRuntimeError(f"expected {no_args-no_optionals} - {no_args} args, got {len(args)}")
	return arg_list
