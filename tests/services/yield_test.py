from time import sleep


def accumulator():
    str_list = [
        "apple",
        "banana",
        "cherry",
        "date",
        "elderberry",
        "fig",
        "grape",
        "honeydew",
        "kiwi",
        "lemon",
        "mango",
        "nectarine",
        "orange",
        "peach",
        "pear",
        "plum",
        "quince",
        "raspberry",
        "strawberry",
        "tangerine",
        "watermelon",
        "xigua",
        "yellowberry",
        "zucchini",
    ]
    for istr in str_list:
        yield istr
        sleep(1)


if __name__ == "__main__":
    acc = accumulator()
    for ac in acc:
        print(ac)
