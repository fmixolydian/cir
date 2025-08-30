from antlr4 import *
from antlr4.InputStream import InputStream
from grammar.CatenaLexer   import CatenaLexer   as CatenaL
from grammar.CatenaParser  import CatenaParser  as CatenaP
from grammar.CatenaVisitor import CatenaVisitor as CatenaV
import sys
from pprint import pprint
from dataclasses import dataclass
from enum import Enum
from interp import *

# GOD DAMMIT PYTHON WHY DONT YOU HAVE A METHOD LIKE list.compact NGAAAH
def compact(l):
	return list(filter(lambda x: x is not None, l))

class CatenaSyntaxError(Exception):
	pass

class Visitor(CatenaV):

	def visitProgram(self, node):
		return self.visit(node.stmt())
	
	def nodeToList(self, node):
		return compact([self.visit(command) for command in node.children]) if node.children else []

	def visitStmt(self, node):
		return Statement(self.nodeToList(node))
	def visitExpr(self, node):
		return Expression(self.nodeToList(node.getChild(1)))
	def visitBlock(self, node):
		return self.visit(node.getChild(1))
	


	def visitCommand(self, node):
		first = node.getChild(0)

		# the only tokens we might get are ARG_SEP and CMD_SEP
		# they're not useful, so discdard them
		if isinstance(first, TerminalNode):
			return
		
		if type(first) in [CatenaP.S_whileContext,
		                   CatenaP.S_ifContext,
						   CatenaP.S_funcContext,
						   CatenaP.S_setContext,
						   CatenaP.S_classContext]:
			# if first node is a while/if, process that instead
			return self.visit(first)

		# get subject and args
		# print()
		# print(type(first))
		nodes = [child.getChild(0) for child in node.children]

		# convert to regular command
		# pprint(nodes)
		if len(nodes) == 1 and not type(nodes[0]) in [CatenaP.IdentContext]:
			# push command
			return CommandPush(self.visit(nodes[0]))
		else:
			return CommandRegular(self.visit(nodes[0]),
			                      [self.visit(node) for node in nodes[1:]
								   if node is not None])

		return None
	
	def visitS_while(self, node):
		# print()
		# print("WHILE")
		return CommandWhile(self.visit(node.children[1]),
		                    self.visit(node.children[2]))
	
	def visitS_elif(self, node):
		return (self.visit(node.getChild(1)),
		        self.visit(node.getChild(3)))
	
	def visitS_else(self, node):
		return (Expression([CommandPush(True)]), self.visit(node.getChild(1)))

	def visitS_if(self, node):
		combinations = []
		combinations.append((self.visit(node.getChild(1)),
		                     self.visit(node.getChild(3))))

		for child in node.children[4:]:
			# print("THE CIHLD IS A ", type(child), child.getText())
			if not isinstance(child, TerminalNode):
				combinations.append(self.visit(child))
		return CommandIf(combinations)

	def visitS_set(self, node):
		return VarSet(self.visit(node.ident()))
	
	def visitS_class(self, node):
		return CatenaClassDefine(self.visit(node.name()), self.visit(node.block()))

	def visitName(self, node):
		# names are jsut one-word identifiers, DUH.
		return node.getText()

	def visitS_func(self, node):
		name = self.visit(node.getChild(1))
		args = []
		body = self.visit(node.getChild(-1))

		for child in node.children[2:-1]:
			if not isinstance(child, TerminalNode):
				args.append(self.visit(child))
		
		return FunctionDefine(name, args, body)

	# convert antlr number into pythonic number
	def visitNumber(self, node):
		# try parsing int
		try: return int(node.getText(), 0)
		except ValueError: pass

		# try parsing float
		try: return float(node.getText())
		except ValueError: pass

		# try parsing boolean
		try: return node.getText() in ["true", "yes", "on", "yay"]
		except ValueError: pass

		return None

	# convert antlr string into pythonic string
	def visitString(self, node):
		return node.getText()[1:-1].encode('utf-8').decode('unicode_escape')
	
	def visitIdent(self, node):
		tokens = node.getText().split('.')
		return Identifier(tokens[0], tokens[1:])
		# return node.getText()

	def visitCondition(self, node):
		return Expression(self.nodeToList(node))
	
	def visitSym(self, node):
		return node.getText()[1:]
