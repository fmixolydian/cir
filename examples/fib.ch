0 | set x
1 | set y
1 | set z

while [z | lt 1000] do
	z | puts
	y       | set x
	z       | set y
	x | + y | set z
end
