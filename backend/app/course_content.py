"""Authored curriculum definitions and deterministic seed builders.

The prose is written for Vietnamese middle-school learners.  Source URLs point
to official Python documentation and the Raspberry Pi Foundation learning
pathway; they are references, not text copied into the lessons.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone

from .models import ExampleType, ExerciseType, RetryPolicy, SourceType


PYTHON_VERSION = "3.12+"
CONTENT_VERSION = "2026.07.24.3"
CONTENT_ACCESSED_AT = datetime(2026, 7, 24, tzinfo=timezone.utc)
EDUCATION_SOURCE = "https://projects.raspberrypi.org/en/pathways/python-intro"


@dataclass(frozen=True)
class LessonSpec:
    title: str
    concept: str
    syntax: str
    demo_code: str
    demo_input: str = ""


COURSE: list[tuple[str, list[LessonSpec]]] = [
    (
        "Làm quen với Python",
        [
            LessonSpec("Python là gì?", "chương trình và câu lệnh", "print('Xin chào')", "print('Python giúp em biến ý tưởng thành chương trình!')"),
            LessonSpec("Chương trình Python đầu tiên", "thứ tự thực hiện câu lệnh", "print('Nội dung')", "print('Dòng đầu tiên')\nprint('Dòng thứ hai')"),
            LessonSpec("Hàm print()", "hiển thị dữ liệu", "print(giá_trị)", "name = 'An'\nprint('Xin chào', name)"),
            LessonSpec("Biến trong Python", "biến và phép gán", "tên_biến = giá_trị", "school = 'THCS Hoa Phượng'\nprint(school)"),
            LessonSpec("Kiểu dữ liệu số nguyên", "kiểu int", "số = 12", "books = 12\nprint(books + 3)"),
            LessonSpec("Kiểu dữ liệu số thực", "kiểu float", "nhiệt_độ = 28.5", "temperature = 28.5\nprint(temperature)"),
            LessonSpec("Chuỗi ký tự", "kiểu str", "lời_chào = 'Xin chào'", "subject = 'Tin học'\nprint('Em thích môn', subject)"),
            LessonSpec("Nhập dữ liệu với input()", "nhận dữ liệu bàn phím", "tên = input('Tên: ')", "name = input('Tên em là: ')\nprint('Chào bạn', name)", "An\n"),
            LessonSpec("Chuyển đổi kiểu dữ liệu", "int(), float() và str()", "tuổi = int(input('Tuổi: '))", "year = '2013'\nprint(int(year) + 1)"),
            LessonSpec("Ôn tập Level 1", "kết hợp biến, input và print", "tên = input(); tuổi = int(input())", "name = input('Tên: ')\nage = int(input('Tuổi: '))\nprint(name, 'sẽ', age + 1, 'tuổi vào năm sau')", "An\n12\n"),
        ],
    ),
    (
        "Phép toán và điều kiện",
        [
            LessonSpec("Phép cộng, trừ, nhân, chia", "toán tử số học", "+  -  *  /", "a, b = 12, 5\nprint(a + b, a - b, a * b, a / b)"),
            LessonSpec("Chia lấy phần nguyên và phần dư", "toán tử // và %", "thương = a // b; dư = a % b", "candies = 17\nprint(candies // 5)\nprint(candies % 5)"),
            LessonSpec("Toán tử so sánh", "các phép so sánh", "==  !=  <  <=  >  >=", "score = 8\nprint(score >= 5)"),
            LessonSpec("Kiểu dữ liệu Boolean", "True và False", "đúng = True", "is_raining = False\nprint(is_raining)"),
            LessonSpec("Câu lệnh if", "rẽ nhánh một phía", "if điều_kiện:\n    câu_lệnh", "age = 12\nif age >= 12:\n    print('Đủ tuổi tham gia')"),
            LessonSpec("Câu lệnh if...else", "rẽ nhánh hai phía", "if điều_kiện:\n    ...\nelse:\n    ...", "number = 7\nif number % 2 == 0:\n    print('Chẵn')\nelse:\n    print('Lẻ')"),
            LessonSpec("Câu lệnh if...elif...else", "nhiều nhánh điều kiện", "if ...:\n    ...\nelif ...:\n    ...\nelse:\n    ...", "score = 8\nif score >= 8:\n    print('Giỏi')\nelif score >= 5:\n    print('Đạt')\nelse:\n    print('Cần cố gắng')"),
            LessonSpec("Kết hợp nhiều điều kiện", "toán tử and, or, not", "a and b; a or b; not a", "age = 13\nhas_ticket = True\nif age >= 12 and has_ticket:\n    print('Mời vào rạp')"),
            LessonSpec("Bài toán kiểm tra số", "kết hợp phép toán và điều kiện", "if số % 5 == 0:", "n = 15\nif n > 0 and n % 5 == 0:\n    print('Số dương chia hết cho 5')"),
            LessonSpec("Ôn tập Level 2", "vận dụng phép toán và rẽ nhánh", "if điểm >= 5:", "score = 7\nif score >= 5:\n    print('Hoàn thành')\nelse:\n    print('Hãy luyện thêm nhé!')"),
        ],
    ),
    (
        "Vòng lặp",
        [
            LessonSpec("Khái niệm vòng lặp", "công việc lặp lại", "for phần_tử in dãy:", "for _ in range(3):\n    print('Luyện tập mỗi ngày')"),
            LessonSpec("Vòng lặp for", "duyệt lần lượt phần tử", "for phần_tử in dãy:", "for flower in ['sen', 'mai', 'đào']:\n    print(flower)"),
            LessonSpec("Hàm range()", "tạo dãy số cho vòng lặp", "range(bắt_đầu, kết_thúc, bước)", "for number in range(1, 6):\n    print(number)"),
            LessonSpec("Vòng lặp while", "lặp khi điều kiện còn đúng", "while điều_kiện:", "count = 3\nwhile count > 0:\n    print(count)\n    count -= 1"),
            LessonSpec("Biến đếm", "đếm số lần hoặc số phần tử", "count += 1", "count = 0\nfor number in range(1, 11):\n    if number % 2 == 0:\n        count += 1\nprint(count)"),
            LessonSpec("Tính tổng bằng vòng lặp", "biến tích lũy", "total += giá_trị", "total = 0\nfor number in range(1, 11):\n    total += number\nprint(total)"),
            LessonSpec("In bảng cửu chương", "vòng lặp và phép nhân", "for i in range(1, 11):", "for i in range(1, 6):\n    print('3 x', i, '=', 3 * i)"),
            LessonSpec("Lệnh break", "dừng vòng lặp sớm", "if điều_kiện:\n    break", "for number in range(1, 10):\n    if number == 6:\n        break\n    print(number)"),
            LessonSpec("Lệnh continue", "bỏ qua một lượt lặp", "if điều_kiện:\n    continue", "for number in range(1, 6):\n    if number == 3:\n        continue\n    print(number)"),
            LessonSpec("Ôn tập Level 3", "kết hợp vòng lặp và điều kiện", "for số in range(...):", "total = 0\nfor number in range(1, 21):\n    if number % 2 == 0:\n        total += number\nprint(total)"),
        ],
    ),
    (
        "Danh sách và chuỗi",
        [
            LessonSpec("Danh sách là gì?", "lưu nhiều giá trị có thứ tự", "danh_sách = [a, b, c]", "colors = ['đỏ', 'xanh', 'vàng']\nprint(colors)"),
            LessonSpec("Tạo và truy cập phần tử danh sách", "chỉ số danh sách", "danh_sách[chỉ_số]", "friends = ['An', 'Bình', 'Chi']\nprint(friends[0])"),
            LessonSpec("Thêm phần tử", "phương thức append()", "danh_sách.append(giá_trị)", "tasks = ['đọc sách', 'làm bài']\ntasks.append('tập thể dục')\nprint(tasks)"),
            LessonSpec("Xóa phần tử", "remove(), pop() và del", "danh_sách.remove(giá_trị)", "numbers = [3, 5, 7]\nnumbers.remove(5)\nprint(numbers)"),
            LessonSpec("Duyệt danh sách bằng vòng lặp", "for với danh sách", "for phần_tử in danh_sách:", "for fruit in ['cam', 'xoài', 'nho']:\n    print(fruit)"),
            LessonSpec("Tìm giá trị lớn nhất và nhỏ nhất", "max() và min()", "max(danh_sách); min(danh_sách)", "scores = [7, 9, 6, 8]\nprint(max(scores), min(scores))"),
            LessonSpec("Tính tổng các phần tử", "sum() và biến tích lũy", "sum(danh_sách)", "numbers = [2, 4, 6, 8]\nprint(sum(numbers))"),
            LessonSpec("Xử lý chuỗi", "phương thức chuỗi", "chuỗi.upper(); chuỗi.lower()", "message = 'Python vui'\nprint(message.upper())"),
            LessonSpec("Tách và nối chuỗi", "split() và join()", "chuỗi.split(','); '-'.join(danh_sách)", "subjects = 'Toán,Ngữ văn,Tin học'\nprint(subjects.split(','))"),
            LessonSpec("Ôn tập Level 4", "kết hợp danh sách, chuỗi và vòng lặp", "for giá_trị in danh_sách:", "scores = [8, 7, 9, 10]\nprint('Điểm cao nhất:', max(scores))\nprint('Tổng điểm:', sum(scores))"),
        ],
    ),
    (
        "Hàm và bài toán tổng hợp",
        [
            LessonSpec("Hàm là gì?", "nhóm câu lệnh có thể dùng lại", "def tên_hàm():", "def greet():\n    print('Chào mừng đến với Python!')\n\ngreet()"),
            LessonSpec("Tạo hàm với def", "định nghĩa và gọi hàm", "def tên_hàm():\n    ...", "def say_name():\n    print('Em là An')\n\nsay_name()"),
            LessonSpec("Tham số của hàm", "truyền dữ liệu vào hàm", "def chào(tên):", "def greet(name):\n    print('Chào', name)\n\ngreet('Bình')"),
            LessonSpec("Giá trị trả về", "từ khóa return", "return kết_quả", "def square(number):\n    return number * number\n\nprint(square(6))"),
            LessonSpec("Biến cục bộ", "phạm vi biến trong hàm", "def hàm():\n    biến = giá_trị", "message = 'bên ngoài'\ndef show():\n    message = 'bên trong'\n    print(message)\nshow()\nprint(message)"),
            LessonSpec("Hàm xử lý số", "hàm nhận và xử lý số", "def kiểm_tra(số):", "def is_even(number):\n    return number % 2 == 0\n\nprint(is_even(12))"),
            LessonSpec("Hàm xử lý chuỗi", "hàm nhận và trả về chuỗi", "def xử_lý(văn_bản):", "def count_words(text):\n    return len(text.split())\n\nprint(count_words('Em yêu Python'))"),
            LessonSpec("Hàm xử lý danh sách", "hàm nhận danh sách", "def trung_bình(các_số):", "def average(numbers):\n    return sum(numbers) / len(numbers)\n\nprint(average([7, 8, 9]))"),
            LessonSpec("Bài toán tổng hợp", "chia bài toán thành hàm nhỏ", "def phân_loại(điểm):", "def classify(score):\n    if score >= 8:\n        return 'Giỏi'\n    if score >= 5:\n        return 'Đạt'\n    return 'Cần cố gắng'\n\nprint(classify(7))"),
            LessonSpec("Dự án nhỏ cuối khóa", "thiết kế chương trình hoàn chỉnh", "def báo_cáo(...):", "def report(name, scores):\n    print(name, 'có điểm trung bình', sum(scores) / len(scores))\n\nreport('An', [8, 9, 7])"),
        ],
    ),
]


OFFICIAL_SOURCES = {
    1: ("An Informal Introduction to Python", "https://docs.python.org/3/tutorial/introduction.html"),
    2: ("More Control Flow Tools", "https://docs.python.org/3/tutorial/controlflow.html"),
    3: ("More Control Flow Tools", "https://docs.python.org/3/tutorial/controlflow.html"),
    4: ("Data Structures", "https://docs.python.org/3/tutorial/datastructures.html"),
    5: ("Defining Functions", "https://docs.python.org/3/tutorial/controlflow.html#defining-functions"),
}


def build_objectives(spec: LessonSpec) -> str:
    inline_syntax = " ".join(spec.syntax.splitlines())
    return "\n".join(
        [
            f"Trình bày được {spec.concept} bằng lời của mình.",
            f"Nhận biết và sử dụng đúng cú pháp `{inline_syntax}`.",
            f"Dự đoán được kết quả của một chương trình ngắn về {spec.title.lower()}.",
            f"Viết và kiểm tra được một chương trình nhỏ áp dụng {spec.concept}.",
        ]
    )


def build_theory(level_title: str, spec: LessonSpec) -> str:
    return f"""Khái niệm là gì?

Trong bài “{spec.title}”, em học về {spec.concept}. Một chương trình Python là tập hợp các chỉ dẫn rõ ràng để máy tính thực hiện theo thứ tự. Ta nên đọc từng dòng từ trên xuống, theo dõi giá trị đang được lưu và dự đoán điều gì sẽ xuất hiện trên màn hình. Hãy liên hệ với một công thức nấu ăn: nguyên liệu giống như dữ liệu, còn từng bước thực hiện giống như câu lệnh.

Dùng khi nào?

{spec.concept.capitalize()} hữu ích khi em cần giải một công việc thành những bước nhỏ, có thể kiểm tra. Trong lớp học, đó có thể là hiển thị thời khóa biểu, xử lý điểm số, đếm số sách hoặc lập báo cáo học tập. Trước khi viết code, em hãy xác định dữ liệu ban đầu, kết quả muốn nhận và các bước biến dữ liệu ban đầu thành kết quả. Cách chuẩn bị này giúp chương trình ngắn gọn và giảm lỗi.

Cú pháp

Dạng cú pháp trọng tâm là `{spec.syntax}`. Python phân biệt chữ hoa với chữ thường và dùng dấu xuống dòng để tách câu lệnh. Với khối lệnh, các dòng bên trong phải được thụt vào đều nhau. Tên biến nên mô tả đúng ý nghĩa, viết bằng chữ thường và dấu gạch dưới. Sau khi gõ, em hãy chạy một ví dụ nhỏ trước, rồi mới thêm bước tiếp theo.

Ví dụ và kết quả

Ví dụ của bài sử dụng tình huống quen thuộc với học sinh. Em hãy đọc code, che phần kết quả, tự dự đoán rồi chạy thử. Tiếp theo, thay đổi đúng một dữ liệu và quan sát phần nào của kết quả thay đổi. Cuối cùng, giải thích bằng lời vai trò của từng dòng. Ba thao tác dự đoán, thử nghiệm và giải thích quan trọng hơn việc chép lại code.

Em cần nhớ

Máy tính làm đúng điều câu lệnh mô tả, không tự đoán ý của người viết. Dữ liệu phải có kiểu phù hợp, tên phải được viết thống nhất, dấu ngoặc và dấu nháy phải đủ. Khi chương trình dài hơn, hãy đặt tên rõ ràng và mỗi dòng chỉ nên đảm nhiệm một việc dễ hiểu.

Dễ nhầm

Không nên nhìn thấy kết quả sai rồi sửa nhiều chỗ cùng lúc. Em hãy đọc thông báo lỗi từ dòng cuối, tìm số dòng được chỉ ra và kiểm tra thay đổi gần nhất. Một lỗi cú pháp làm chương trình chưa thể chạy; một lỗi logic cho phép chạy nhưng cho kết quả không mong muốn. Hai loại lỗi cần cách kiểm tra khác nhau.

Tự kiểm tra

Em có thể giải thích {spec.concept} cho một bạn chưa học không? Nếu đổi dữ liệu trong ví dụ, em dự đoán được kết quả mới không? Nếu câu trả lời chưa chắc chắn, hãy chạy lại hai ví dụ đầu và ghi ra giấy giá trị sau từng dòng."""


def build_common_mistakes(spec: LessonSpec) -> str:
    return "\n".join(
        [
            f"Viết sai cú pháp trọng tâm `{spec.syntax}` hoặc thiếu dấu câu cần thiết.",
            "Dùng một tên biến trước khi gán giá trị, hoặc viết tên không thống nhất.",
            "Nhầm dữ liệu dạng chuỗi với dữ liệu dạng số khi tính toán.",
            "Sửa nhiều dòng cùng lúc nên khó xác định thay đổi nào gây lỗi.",
        ]
    )


def build_prerequisites(level_number: int, lesson_number: int) -> str:
    if level_number == 1 and lesson_number == 1:
        return "Biết sử dụng bàn phím và trình duyệt web."
    if lesson_number == 1:
        previous = COURSE[level_number - 2][1][-1].title
        return f"Đã hoàn thành {previous} và biết chạy một chương trình Python."
    previous = COURSE[level_number - 1][1][lesson_number - 2].title
    return f"Đã học bài trước: {previous}."


def _example_variants(
    level_number: int, lesson_number: int, spec: LessonSpec
) -> list[tuple[str, str, str, str, str]]:
    tag = f"L{level_number}B{lesson_number}"
    if level_number == 1:
        variants = [
            (spec.demo_code, spec.demo_input),
            ("name = input('Tên: ')\nprint('Chào', name)", "Lan\n"),
            (f"books = {lesson_number + 4}\nprint('Số sách đang có:', books)", ""),
            (f"topic = {spec.title!r}\nprint('Đang ôn:', topic)\nprint('Số chữ:', len(topic))", ""),
            (f"age = {11 + lesson_number}\nnext_age = age + 1\nprint('Tuổi năm sau:', next_age)", ""),
            (f"name = input('Tên: ')\nminutes = int(input('Phút học: '))\nprint(name, 'đã học', minutes, 'phút - {tag}')", "Minh\n25\n"),
        ]
    elif level_number == 2:
        variants = [
            (spec.demo_code, spec.demo_input),
            ("score = int(input('Điểm: '))\nprint('Đạt:', score >= 5)", "8\n"),
            (f"saved = {lesson_number * 10}\nprice = {lesson_number * 7}\nprint('Còn lại:', saved - price)", ""),
            (f"a = {lesson_number + 5}\nb = {lesson_number}\nprint(a > b and a - b > 0)", ""),
            (f"number = {lesson_number * 3}\nif number % 2 == 0:\n    print('Chẵn')\nelse:\n    print('Lẻ')", ""),
            ("score = int(input('Điểm: '))\nif score >= 8:\n    print('Mức A')\nelif score >= 5:\n    print('Mức B')\nelse:\n    print('Mức C')", "7\n"),
        ]
    elif level_number == 3:
        variants = [
            (spec.demo_code, spec.demo_input),
            ("limit = int(input('Giới hạn: '))\nfor number in range(1, limit + 1):\n    print(number)", "3\n"),
            (f"steps = [{lesson_number * 100}, {lesson_number * 120}, {lesson_number * 80}]\ntotal = 0\nfor value in steps:\n    total += value\nprint(total)", ""),
            (f"count = 0\nfor number in range(1, {lesson_number + 6}):\n    if number % 2 == 0:\n        count += 1\nprint(count)", ""),
            (f"for number in range({lesson_number}, {lesson_number + 4}):\n    print(number)", ""),
            ("limit = int(input('N: '))\ntotal = 0\nfor number in range(1, limit + 1):\n    if number % 2 == 1:\n        total += number\nprint(total)", "7\n"),
        ]
    elif level_number == 4:
        variants = [
            (spec.demo_code, spec.demo_input),
            ("subject = input('Môn học: ')\nsubjects = ['Toán', 'Văn']\nsubjects.append(subject)\nprint(subjects)", "Tin\n"),
            (f"scores = [{lesson_number + 5}, {lesson_number + 6}, {lesson_number + 7}]\nprint('Cao nhất:', max(scores))", ""),
            (f"words = {spec.title!r}.lower().split()\nfor word in words:\n    print(word)", ""),
            (f"items = ['{tag}', 'Python', 'THCS']\nprint(items[0])\nprint(len(items))", ""),
            ("values = [int(value) for value in input('Điểm: ').split()]\nprint('Tổng:', sum(values))\nprint('Lớn nhất:', max(values))", "6 8 9\n"),
        ]
    else:
        variants = [
            (spec.demo_code, spec.demo_input),
            ("def greet(name):\n    return 'Chào ' + name\n\nname = input('Tên: ')\nprint(greet(name))", "Mai\n"),
            (f"def bonus(score):\n    return score + {lesson_number}\n\nprint(bonus(7))", ""),
            (f"def describe(topic):\n    return topic + ' | {tag}'\n\nprint(describe({spec.title!r}))", ""),
            (f"def is_ready(done):\n    if done >= {lesson_number}:\n        return True\n    return False\n\nprint(is_ready({lesson_number + 1}))", ""),
            ("def average(numbers):\n    return sum(numbers) / len(numbers)\n\ndef report(name, numbers):\n    print(name, 'có trung bình', average(numbers))\n\nreport('An', [7, 8, 9])", ""),
        ]

    names = [
        "Bước đầu với kiến thức mới",
        "Dữ liệu đi từ input đến output",
        "Tình huống trong lớp học",
        "Kết nối với kiến thức đã học",
        "Tìm lỗi và xem bản sửa đúng",
        "Thử thách nhiều bước",
    ]
    objectives = [
        f"Nhận biết cú pháp cơ bản của {spec.title.lower()}.",
        "Theo dõi dữ liệu từ bàn phím đến kết quả.",
        "Áp dụng kiến thức vào một tình huống gần gũi.",
        "Kết hợp bài hiện tại với kiến thức đã học.",
        "Phân biệt lỗi cú pháp, lỗi kiểu dữ liệu và lỗi logic.",
        "Lập kế hoạch rồi giải một nhiệm vụ có nhiều bước.",
    ]
    situations = [
        f"Em cần xem một ví dụ ngắn về {spec.concept}.",
        "Chương trình nhận một giá trị mẫu rồi hiển thị kết quả.",
        "Một bạn đang ghi lại hoạt động học tập trong ngày.",
        "Em ôn lại bài cũ trong khi sử dụng kiến thức mới.",
        "Một phiên bản trước đã viết sai tên, kiểu dữ liệu hoặc điều kiện; code dưới đây là bản đã sửa.",
        "Em kết hợp nhiều câu lệnh để tạo một báo cáo nhỏ.",
    ]
    variants = [
        pair
        if index == 0
        else (f"# {tag} · {spec.title}\n{pair[0]}", pair[1])
        for index, pair in enumerate(variants)
    ]
    return [
        (names[i], objectives[i], situations[i], variants[i][0], variants[i][1])
        for i in range(6)
    ]


def build_examples(level_number: int, lesson_number: int, spec: LessonSpec) -> list[dict]:
    rows = []
    for index, (title, objective, situation, code, sample_input) in enumerate(
        _example_variants(level_number, lesson_number, spec), 1
    ):
        example_type = list(ExampleType)[index - 1].value
        rows.append(
            {
                "title": title,
                "example_type": example_type,
                "objective": objective,
                "situation": situation,
                "source_code": code,
                "sample_input": sample_input,
                "explanation": (
                    f"Đọc lần lượt từng dòng để theo dõi {spec.concept}. "
                    "Dự đoán kết quả trước khi chạy, sau đó đổi một dữ liệu và so sánh. "
                    + (
                        "Ở phiên bản sai thường gặp, học sinh dễ quên chuyển kiểu, viết sai tên hoặc đặt điều kiện chưa đúng; đoạn code hiển thị là bản đã sửa và có thể chạy."
                        if example_type == ExampleType.DEBUGGING.value
                        else "Mỗi giá trị được xử lý đúng theo thứ tự xuất hiện trong chương trình."
                    )
                ),
                "concepts": json.dumps(
                    [spec.concept, spec.syntax], ensure_ascii=False
                ),
                "extension_question": (
                    f"Em sẽ thay đổi dữ liệu nào để tạo một kết quả khác cho {spec.title.lower()}?"
                ),
                "order_index": index,
                "is_active": True,
            }
        )
    return rows


def _homework_solution(level_number: int, lesson_number: int) -> tuple[str, list[str]]:
    if level_number == 1:
        return (
            f"name = input().strip()\nnumber = int(input())\nprint(name, number + {lesson_number})",
            ["An\n10\n", "Bình\n7\n"],
        )
    if level_number == 2:
        divisor = lesson_number % 4 + 2
        return (
            f"number = int(input())\nif number % {divisor} == 0:\n    print('Đúng')\nelse:\n    print('Chưa đúng')",
            [f"{divisor * 3}\n", f"{divisor * 3 + 1}\n"],
        )
    if level_number == 3:
        return (
            f"limit = int(input())\ntotal = 0\nfor number in range(1, limit + 1):\n    if number % {lesson_number % 2 + 2} == 0:\n        total += number\nprint(total)",
            ["8\n", "12\n"],
        )
    if level_number == 4:
        return (
            "items = [item.strip() for item in input().split(',') if item.strip()]\nprint(len(items))\nprint(items[0])",
            ["Toán,Văn,Tin\n", "đỏ,xanh\n"],
        )
    return (
        f"def transform(number):\n    return number * {lesson_number + 1}\n\nnumber = int(input())\nprint(transform(number))",
        ["3\n", "5\n"],
    )


def _debug_pair(level_number: int, tag: str) -> tuple[str, str]:
    if level_number == 1:
        return (
            f"# {tag}: sửa NameError\nstudent_name = 'An'\nprint(studen_name)",
            f"# {tag}: bản sửa đúng\nstudent_name = 'An'\nprint(student_name)",
        )
    if level_number == 2:
        return (
            f"# {tag}: sửa SyntaxError\nscore = 8\nif score >= 5\n    print('Đạt')",
            f"# {tag}: bản sửa đúng\nscore = 8\nif score >= 5:\n    print('Đạt')",
        )
    if level_number == 3:
        return (
            f"# {tag}: kết quả đang thiếu số 5\nfor number in range(1, 5):\n    print(number)",
            f"# {tag}: bản sửa đúng\nfor number in range(1, 6):\n    print(number)",
        )
    if level_number == 4:
        return (
            f"# {tag}: sửa IndexError\nsubjects = ['Toán', 'Văn', 'Tin']\nprint(subjects[3])",
            f"# {tag}: bản sửa đúng\nsubjects = ['Toán', 'Văn', 'Tin']\nprint(subjects[2])",
        )
    return (
        f"# {tag}: hàm chưa trả kết quả\ndef double(number):\n    number * 2\n\nprint(double(6))",
        f"# {tag}: bản sửa đúng\ndef double(number):\n    return number * 2\n\nprint(double(6))",
    )


def build_exercises(
    level_number: int, lesson_number: int, spec: LessonSpec
) -> list[dict]:
    examples = build_examples(level_number, lesson_number, spec)
    homework_code, homework_inputs = _homework_solution(level_number, lesson_number)
    practice_codes = [row["source_code"] for row in examples]
    practice_inputs = [row["sample_input"] for row in examples]
    definitions = [
        (ExerciseType.BASIC.value, "Nhận biết cú pháp", "CƠ BẢN", 5),
        (ExerciseType.BASIC.value, "Thay đổi dữ liệu", "CƠ BẢN", 5),
        (ExerciseType.BASIC.value, "Dự đoán kết quả", "CƠ BẢN", 7),
        (ExerciseType.APPLICATION.value, "Ứng dụng trong học tập", "VỪA", 12),
        (ExerciseType.APPLICATION.value, "Kết hợp hai kỹ năng", "VỪA", 15),
        (ExerciseType.DEBUGGING.value, "Tìm và sửa lỗi", "VỪA", 10),
        (ExerciseType.CHALLENGE.value, "Thử thách mở rộng", "KHÓ", 20),
    ]
    rows: list[dict] = []
    for index, (kind, suffix, difficulty, minutes) in enumerate(definitions, 1):
        code_index = min(index - 1, len(practice_codes) - 1)
        solution = practice_codes[code_index]
        sample_input = practice_inputs[code_index]
        debug_starter = None
        if kind == ExerciseType.DEBUGGING.value:
            debug_starter, solution = _debug_pair(
                level_number, f"L{level_number}B{lesson_number}"
            )
            sample_input = ""
        rows.append(
            {
                "title": f"{suffix}: {spec.title}",
                "exercise_type": kind,
                "description": (
                    (
                        f"Đoạn code cho sẵn về {spec.concept} có một lỗi. "
                        "Hãy dự đoán lỗi, chạy để đọc thông báo, rồi sửa để chương trình cho kết quả mong muốn."
                    )
                    if kind == ExerciseType.DEBUGGING.value
                    else (
                        f"Viết chương trình về {spec.concept}. {suffix.lower()} bằng cách "
                        "đọc yêu cầu, dự đoán kết quả, chạy thử và tự sửa nếu cần."
                    )
                ),
                "input_description": (
                    "Dữ liệu được nhập theo đúng thứ tự trong ví dụ."
                    if sample_input
                    else "Không cần nhập dữ liệu."
                ),
                "output_description": "In kết quả rõ ràng, đúng kiểu dữ liệu và đúng thứ tự.",
                "constraints": (
                    f"Chỉ dùng kiến thức đã học đến bài {lesson_number} của Level {level_number}; "
                    "không đọc file, không truy cập mạng và không dùng thư viện ngoài."
                ),
                "sample_inputs": json.dumps([sample_input], ensure_ascii=False),
                "sample_outputs": "[]",
                "starter_code": debug_starter
                or (
                    f"# {spec.title}\n"
                    f"# Mục tiêu: {suffix.lower()}\n"
                    f"# Cú pháp gợi ý: {spec.syntax}\n"
                ),
                "hints": json.dumps(
                    [
                        f"Nhắc lại cú pháp: {spec.syntax}",
                        "Làm từng bước nhỏ và dùng print() để kiểm tra.",
                    ],
                    ensure_ascii=False,
                ),
                "solution_code": solution,
                "explanation": (
                    f"Lời giải mẫu áp dụng {spec.concept}; giáo viên có thể mở sau khi học sinh hoàn thành."
                ),
                "grading_criteria": "Hoàn thành đúng output mẫu và không phát sinh lỗi khi chạy.",
                "assessed_concepts": spec.concept,
                "estimated_minutes": minutes,
                "difficulty": difficulty,
                "max_score": 0,
                "retry_policy": RetryPolicy.UNLIMITED.value,
                "order_index": index,
                "is_required": kind != ExerciseType.CHALLENGE.value,
                "is_active": True,
            }
        )

    rows.append(
        {
            "title": f"Bài tập về nhà: {spec.title}",
            "exercise_type": ExerciseType.HOMEWORK.value,
            "description": (
                f"Bối cảnh: em cần tạo một chương trình nhỏ chứng minh mình đã vận dụng được {spec.concept}. "
                "Đọc dữ liệu theo mẫu, xử lý bằng kiến thức của bài và in kết quả chính xác. "
                "Đây là bài chính thức và chỉ được nộp một lần."
            ),
            "input_description": "Hai dòng hoặc một dòng dữ liệu theo đúng các bộ mẫu đã cho.",
            "output_description": "Kết quả xử lý cuối cùng; không in thông tin thừa.",
            "constraints": (
                "Chương trình dài tối đa 20.000 ký tự; không import thư viện, không đọc file, "
                "không truy cập mạng; phải chạy được với cả hai bộ dữ liệu mẫu."
            ),
            "sample_inputs": json.dumps(homework_inputs, ensure_ascii=False),
            "sample_outputs": "[]",
            "starter_code": (
                f"# Bài tập về nhà — {spec.title}\n"
                "# Đọc input, xử lý và in đúng output yêu cầu.\n"
            ),
            "hints": json.dumps(
                [
                    f"Ôn lại cú pháp `{spec.syntax}`.",
                    "Thử thủ công với bộ input thứ nhất trước khi nộp.",
                    "Kiểm tra kiểu dữ liệu của từng giá trị.",
                ],
                ensure_ascii=False,
            ),
            "solution_code": homework_code,
            "explanation": (
                f"Lời giải tham khảo sử dụng trực tiếp {spec.concept} và tách rõ bước nhập, xử lý, xuất."
            ),
            "grading_criteria": (
                "Đúng yêu cầu và hai bộ mẫu: 6 điểm; code rõ ràng: 2 điểm; "
                "dùng đúng kiến thức, không có thao tác cấm: 2 điểm."
            ),
            "assessed_concepts": f"{spec.concept}; đọc input; in output; kiểm tra lỗi",
            "estimated_minutes": 25,
            "difficulty": "VỪA",
            "max_score": 10,
            "retry_policy": RetryPolicy.SINGLE_SUBMISSION.value,
            "order_index": 8,
            "is_required": True,
            "is_active": True,
        }
    )
    return rows


def build_sources(level_number: int) -> list[dict]:
    official_title, official_url = OFFICIAL_SOURCES[level_number]
    return [
        {
            "title": official_title,
            "publisher": "Python Software Foundation",
            "author": "Python Documentation Authors",
            "url": official_url,
            "source_type": SourceType.OFFICIAL_DOCUMENTATION.value,
            "python_version": PYTHON_VERSION,
            "license": "Python Software Foundation License Version 2",
            "accessed_at": CONTENT_ACCESSED_AT,
            "last_checked_at": None,
            "is_primary_source": True,
            "is_active": True,
            "domain_approved": True,
            "check_status": "VALIDATED_FORMAT",
        },
        {
            "title": "Introduction to Python",
            "publisher": "Raspberry Pi Foundation",
            "author": "Raspberry Pi Foundation",
            "url": EDUCATION_SOURCE,
            "source_type": SourceType.EDUCATIONAL_PROJECT.value,
            "python_version": PYTHON_VERSION,
            "license": None,
            "accessed_at": CONTENT_ACCESSED_AT,
            "last_checked_at": None,
            "is_primary_source": False,
            "is_active": True,
            "domain_approved": True,
            "check_status": "VALIDATED_FORMAT",
        },
    ]
