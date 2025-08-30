require 'measure' | set M

M.start

0 | set i
while i | lt 10 do
	0 | set j
	while j | lt 10 do
		0 | set k
		while k | lt 10 do
			
			k
			+ [j | * 10]
			+ [i | * 10 | * 10]
			puts

			k | + 1 | set k
		end
		j | + 1 | set j
	end
	i | + 1 | set i
end

M.stop | format "took %f seconds" | puts
