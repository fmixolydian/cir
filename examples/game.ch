require :catray | expand

class Grid do

	(element to fill array with will be popped from the stack)
	func new! w, h do
		w | set this.w
		h | set this.h
		list [] | * w | * h | set this.data
	end

	func index x, y do
		if x | lt w | and,
		   y | lt h | and,
		   x | ge 0 | and,
		   y | ge 0 then
			x | + [y | * this.w]
		else nil end
	end

	func at x, y do
		this.data.at [this.index x, y]
	end

	func replace x, y do
		this.data.replace [this.index x, y]
	end
end

class Main do
	func setup do end

	func loop do
		window.clear RAYWHITE
		range 10 | each do
			set i
			rectangle [vec2 [i | * 15 | + 10], 10] [vec2 10 10] | fill RED
		end
	end
end

window.init [vec2 800 450]
window.loadstate :main, Main
window.start :main
