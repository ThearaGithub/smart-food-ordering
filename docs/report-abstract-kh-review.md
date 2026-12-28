# Khmer abstract - review sheet

This is **not** part of the report. It exists so a Khmer speaker can check page i
sentence by sentence: the Khmer line, then what it is supposed to say in English.

Edit only `docs/report-abstract-kh.md`, then rebuild:

```bash
python scripts/build_report.py
```

| # | Khmer (as printed on page i) | Meaning in English |
|---|---|---|
| 1 | របាយការណ៍នេះបង្ហាញពីការរចនា និងការបង្កើតប្រព័ន្ធកម្ម៉ង់អាហារឆ្លាតវៃ ដែលដាក់មុខងារពីរសំខាន់ក្នុងលំហូរកម្ម៉ង់តែមួយ៖ ការណែនាំមុខម្ហូបសម្រាប់អតិថិជន និងការគណនាកាឡូរីនៃការកម្ម៉ង់។ | This report presents the design and construction of a smart food ordering system that places two main functions in a single ordering flow: recommending dishes to the customer, and calculating the calories of the order. |
| 2 | ប្រព័ន្ធសរសេរដោយ Python ជាមួយ FastAPI និង SQLite ហើយដាក់ឲ្យដំណើរការនៅលើ Render។ | The system is written in Python with FastAPI and SQLite, and is deployed on Render. |
| 3 | ការណែនាំប្រើសញ្ញាបីយ៉ាង គឺការកម្ម៉ង់ជាមួយគ្នាក្នុងអតីតកាល ភាពស្រដៀងនៃស្លាកមុខម្ហូប និងភាពពេញនិយម ហើយរាល់ការណែនាំបង្ហាញហេតុផលរបស់ខ្លួន។ | The recommendation uses three signals - past co-ordering, similarity of dish tags, and popularity - and every suggestion shows its own reason. |
| 4 | ការគណនាកាឡូរីបង្ហាញកាឡូរីក្នុងមួយមុខ សរុបនៃការកម្ម៉ង់ និងការប្រៀបធៀបជាមួយគោលដៅប្រចាំថ្ងៃរបស់អតិថិជន។ | The calorie calculation shows the calories per dish, the total for the order, and the comparison with the customer's daily target. |
| 5 | តម្លៃ និងកាឡូរីគណនាឡើងវិញពីមូលដ្ឋានទិន្នន័យនៅពេលបញ្ជាទិញ ដូច្នេះអតិថិជនមិនអាចកែប្រែវាបានទេ។ | Price and calories are recomputed from the database at checkout, so the customer cannot alter them. |
| 6 | យើងផ្ទៀងផ្ទាត់ប្រព័ន្ធដោយការធ្វើតេស្តស្វ័យប្រវត្តិចំនួន 165 ដែលគ្របដណ្តប់ 95% នៃកូដ និងដោយការវាស់ពេលវេលាឆ្លើយតប ដែលបាន p95 ត្រឹម 1.6 មីលីវិនាទី ធៀបនឹងគោលដៅ 200 មីលីវិនាទី។ | We verified the system with 165 automated tests covering 95% of the code, and by measuring response time, which reached p95 of 1.6 ms against a target of 200 ms. |
| 7 | ប្រព័ន្ធត្រូវបានផ្ទៀងផ្ទាត់ពីខាងក្រៅដោយស្គ្រីបដែលបញ្ជាទិញពិតប្រាកដលើសេវាសាធារណៈ។ | The system was verified from outside by a script that places a real order on the public service. |
| 8 | ចំណុចខ្វះខាតគឺការវាយតម្លៃភាពងាយស្រួលប្រើតាម SUS ដែលមិនទាន់បានធ្វើ ដូច្នេះរបាយការណ៍នេះមិនអះអាងពិន្ទុ SUS ទេ។ | The shortfall is the SUS usability evaluation, which has not been carried out, so this report makes no claim about a SUS score. |
| 9 | ពាក្យគន្លឹះ៖ ប្រព័ន្ធណែនាំ ការគណនាកាឡូរី FastAPI SQLite ការធ្វើតេស្តស្វ័យប្រវត្តិ | Keywords: recommender system, calorie calculation, FastAPI, SQLite, automated testing |

## What to check in particular

- **Register.** The wording is plain, written for a reader who knows the project.
  If your department expects a more formal register (e.g. ការសិក្សាស្រាវជ្រាវ style
  phrasing instead of របាយការណ៍នេះបង្ហាញពី), change it - meaning stays the same.
- **Technical terms.** I left *FastAPI*, *SQLite*, *Render*, *SUS*, *p95* in Latin
  script, which is normal in Khmer technical writing. If you prefer a Khmer gloss
  for *recommendation* (ប្រព័ន្ធណែនាំ) or *calorie* (កាឡូរី), pick one form and use it
  everywhere, including the keyword line.
- **Spelling and spacing.** Khmer has no spaces between words but does use spaces
  between phrases; check the phrase breaks read naturally.
- **Numbers.** Digits are Arabic (165, 95%, 1.6) for consistency with the tables.
  Convert to Khmer numerals only if the department asks for it.
