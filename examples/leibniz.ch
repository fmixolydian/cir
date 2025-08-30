func swap do
	set x | set y | y | x
end

0 | set pi
range 10000 | each do
	set i
	i | if % 2 then -1 else 1 end | set n
	i | * 2 | + 1                 | set d
	n | / d | + pi | set pi

	if i | % 100000 | eq 0 then i | puts end
end

pi | * 4 | set pi

pi | puts
