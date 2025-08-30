try
	10
	/ a
rescue MathError
	"Error: division by zero" | stderr.puts
end
