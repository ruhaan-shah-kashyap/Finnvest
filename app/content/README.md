# Finnvest lesson content

There are exactly **50 lesson files**, numbered `lesson_001.json` through `lesson_050.json`, across **five** units. The exact lesson titles come from the original `Finnovate Lessons.docx`.

Each JSON file contains:
- `intro`: lesson objective
- `sections`: three original teaching cards, each with `heading`, `body`, and `takeaway`
- `example`: concrete worked scenario
- `practice`: the original practice activity description from the owner's document
- `summary`: main takeaways
- `questions`: three graded multiple-choice questions, including an applied scenario

The API hides answer keys when serving lessons and grades responses server-side.

Files starting with `_` are templates/metadata and are ignored during seeding. Files are UTF-8 encoded and revalidated on startup. Change lesson content here, then restart the server for changes to appear in an existing database.

The practice descriptions reflect planned mini-games, not finished drag-and-drop simulators. An applied scenario question is functional in every lesson. The AI Coach/video generator is not integrated.
