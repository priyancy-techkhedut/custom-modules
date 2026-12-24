
def admin_only(original_function):
    def wrapper(user_role):
        if user_role == "admin":
            return original_function() # The "Gate" opens
        else:
            return "Access Denied! You are not an admin." # The "Gate" stays shut
    return wrapper

@admin_only
def delete_database():
    return "Database Deleted!"

# Scenarios
print(delete_database("guest")) # Output: Access Denied!
print(delete_database("admin")) #