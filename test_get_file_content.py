from functions.get_file_content import get_file_content
from config import MAX_CHARS


def main():
    content = get_file_content("calculator", "lorem.txt")
    print("Result for lorem.txt:")
    print(f"Length: {len(content)}")
    print(f"Ends with truncation message: {content.endswith(f'[...File \"lorem.txt\" truncated at {MAX_CHARS} characters]')}")
    print()

    print("Result for main.py:")
    print(get_file_content("calculator", "main.py"))
    print()

    print("Result for pkg/calculator.py:")
    print(get_file_content("calculator", "pkg/calculator.py"))
    print()

    print("Result for /bin/cat:")
    print(get_file_content("calculator", "/bin/cat"))
    print()

    print("Result for pkg/does_not_exist.py:")
    print(get_file_content("calculator", "pkg/does_not_exist.py"))


if __name__ == "__main__":
    main()
