class Animal do
	"makes a sound" | set sound
	
	func makesound ?name do
		this.sound | [name | fallback "an animal"] | format "%s %s\n" | puts :nonl
	end
end

class Dog do
	extend Animal
	"barks" | set sound
end

class Cat do
	extend Animal
	"meows" | set sound
end

Animal | makesound
Dog    | makesound "Pluto"
Cat    | makesound "Beatrix"
