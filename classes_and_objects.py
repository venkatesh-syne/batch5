class Student:
    def __init__(self, name, age):
        self.name = name
        self.age = age

    def introduce(self):
        return f"Hi, my name is {self.name} and I am {self.age} years old."


# Objects are instances of the Student class.
student1 = Student("Asha", 20)
student2 = Student("Ravi", 22)

print(student1.introduce())
print(student2.introduce())
