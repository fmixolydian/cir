from antlr4 import *
from antlr4.InputStream import InputStream
from grammar.CatenaLexer   import CatenaLexer   as CatenaL
from grammar.CatenaParser  import CatenaParser  as CatenaP
from grammar.CatenaVisitor import CatenaVisitor as CatenaV
import sys
from pprint import pprint
from dataclasses import dataclass
from enum import Enum
import parse
import interp
import importlib
import importlib.util
import cProfile

class Catena():

	MyClass = interp.CatenaClass({'test': 21})

	def require(_, c, s, a, o):
		try:
			spec = importlib.util.spec_from_file_location(a[0], f"{sys.path[0]}/{a[0]}.py")
			module = importlib.util.module_from_spec(spec)
			spec.loader.exec_module(module)
			s.push(module.init_ct_module())
		except (FileNotFoundError, AttributeError):
			raise interp.CatenaRuntimeError(f"module not found: {a[0]}")

	def reset(self):
		self.scope = interp.ScopeStack()

		self.scope.set("nil", None)

		self.scope.set("require",  interp.EmulatedFunction(self.require))
		self.scope.set("expand",   interp.EmulatedFunction(lambda c, s, a, o: c.stack[-1].update(s.pop())))

		self.scope.set("drop",     interp.EmulatedFunction(lambda c, S, a, o: S.pop()))
		self.scope.set("dup",      interp.EmulatedFunction(lambda c, S, a, o: S.push(S.peek())))

		self.scope.set("continue", interp.EmulatedFunction(lambda c, S, a, o: exec('raise interp.CatenaContinue()')))
		self.scope.set("break",    interp.EmulatedFunction(lambda c, S, a, o: exec('raise interp.CatenaBreak(a[0] if len(a) > 0 else 1)')))

		self.scope.set("list",     interp.EmulatedFunction(lambda c, S, a, o: S.push([*a])))
		self.scope.set("range",    interp.EmulatedFunction(lambda c, S, a, o: S.push(range(*a))))
		self.scope.set("ARGV",     sys.argv[1:])

		self.scope.set("puts",   interp.EmulatedFunction(lambda c, S, a, o: print(S.pop(), end="" if "nonl" in a else "\n")))
		self.scope.set("pprint", interp.EmulatedFunction(lambda c, S, a, o: pprint(S.pop())))
		self.scope.set("format", interp.EmulatedFunction(lambda c, S, a, o: S.push(a[0] % tuple([S.pop() for i in range(a[0].count('%')-a[0].count('\\%'))]))))
		self.scope.set("?s",     interp.EmulatedFunction(lambda c, S, a, o: pprint(S.stack)))
		self.scope.set("MyClass", self.MyClass)

	def execute(self, data):
		stream  = InputStream(data)
		nodes   = CatenaP(CommonTokenStream(CatenaL(stream)))

		visitor = parse.Visitor()
		program = visitor.visit(nodes.program())

		# pprint(program)

		self.reset()
		
		try:
			program.eval(self.scope, interp.Stack())
		except (interp.CatenaContinue):
			raise interp.CatenaRuntimeError("continue outside loop")
		except (interp.CatenaBreak):
			raise interp.CatenaRuntimeError("break outside loop")
		


def main():
	cat = Catena()
	try:
		Catena().execute(sys.stdin.read())
	except interp.CatenaRuntimeError as E:
		print(f"\033[31mRuntime Error: {E}\033[0m")
		sys.exit(1)


if __name__ == '__main__':
	main()
