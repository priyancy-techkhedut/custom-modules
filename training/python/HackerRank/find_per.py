n = int(input())
student_data = {}

for i in range(n):

    line = input().split()

    name = line[0]
    scores = [float(x) for x in line[1:]]

    # Store in dictionary
    student_data[name] = scores

# Get the target name
query_name = input()

# Extract scores for that specific name
if query_name in student_data:
    target_scores = student_data[query_name]

    # Calculate Average
    avg = sum(target_scores) / len(target_scores)

    # Print formatted to 2 decimal places
    print(f"{avg:.2f}")