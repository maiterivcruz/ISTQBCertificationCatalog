# Before & After: Roman Numeral Formatting Example

## Real Exam Question Example

From the database (Question ID: 2686):

### BEFORE (Raw Database Storage)
```
Which of the following statements about coverage in Agile test reporting are TRUE? i. Code coverage alone is not sufficient to demonstrate overall product quality. ii. Requirements coverage links automated tests to user stories and acceptance criteria. iii. Exploratory testing coverage can be reported through session-based test management. iv. Test type coverage ensures that acceptance criteria for individual user stories are verified. v. Infrastructure coverage is calculated by linking automated acceptance tests to user stories.
```

### How It Rendered (BEFORE)
Displayed as one long paragraph, difficult to read:
```
Which of the following statements about coverage in Agile test reporting are TRUE? i. Code coverage 
alone is not sufficient to demonstrate overall product quality. ii. Requirements coverage links automated 
tests to user stories and acceptance criteria. iii. Exploratory testing coverage can be reported through 
session-based test management. iv. Test type coverage ensures that acceptance criteria for individual user 
stories are verified. v. Infrastructure coverage is calculated by linking automated acceptance tests to 
user stories.
```

---

## AFTER Implementation

### HTML Generated (AFTER)
```html
Which of the following statements about coverage in Agile test reporting are TRUE? 
<br><span class="roman-item">i. Code coverage alone is not sufficient to demonstrate overall product quality. </span>
<br><span class="roman-item">ii. Requirements coverage links automated tests to user stories and acceptance criteria. </span>
<br><span class="roman-item">iii. Exploratory testing coverage can be reported through session-based test management. </span>
<br><span class="roman-item">iv. Test type coverage ensures that acceptance criteria for individual user stories are verified. </span>
<br><span class="roman-item">v. Infrastructure coverage is calculated by linking automated acceptance tests to user stories.</span>
```

### How It Renders Now (AFTER)
Clean, organized list format with proper indentation:

```
Which of the following statements about coverage in Agile test reporting are TRUE?
    i. Code coverage alone is not sufficient to demonstrate overall product quality.
    ii. Requirements coverage links automated tests to user stories and acceptance criteria.
    iii. Exploratory testing coverage can be reported through session-based test management.
    iv. Test type coverage ensures that acceptance criteria for individual user stories are verified.
    v. Infrastructure coverage is calculated by linking automated acceptance tests to user stories.
```

---

## Another Example: User Story Slicing Question

### Database Storage (BEFORE)
```
Which of the following statements about applying user story slicing to achieve testable user stories are TRUE? i. Splitting a user story into tasks such as "enter data," "upload document," and "submit form" is workflow slicing that creates testable increments. ii. Starting with the simplest happy-path example makes the user story immediately verifiable and builds a foundation for edge cases later. iii. Separating backend processing logic from the UI enables testing outputs via APIs before UI workflows exist. iv. Beginning with rare exception cases ensures maximum coverage early in development. v. Creating a thin slice that spans database, logic, and UI should be used for every user story to ensure testability.
```

### Display (BEFORE)
```
Which of the following statements about applying user story slicing to achieve testable user stories are 
TRUE? i. Splitting a user story into tasks such as "enter data," "upload document," and "submit form" is 
workflow slicing that creates testable increments. ii. Starting with the simplest happy-path example makes 
the user story immediately verifiable and builds a foundation for edge cases later. iii. Separating backend 
processing logic from the UI enables testing outputs via APIs before UI workflows exist. iv. Beginning with 
rare exception cases ensures maximum coverage early in development. v. Creating a thin slice that spans 
database, logic, and UI should be used for every user story to ensure testability.
```

### Display (AFTER)
```
Which of the following statements about applying user story slicing to achieve testable user stories are 
TRUE?
    i. Splitting a user story into tasks such as "enter data," "upload document," and "submit form" is 
       workflow slicing that creates testable increments.
    ii. Starting with the simplest happy-path example makes the user story immediately verifiable and 
        builds a foundation for edge cases later.
    iii. Separating backend processing logic from the UI enables testing outputs via APIs before UI 
         workflows exist.
    iv. Beginning with rare exception cases ensures maximum coverage early in development.
    v. Creating a thin slice that spans database, logic, and UI should be used for every user story to 
       ensure testability.
```

---

## Key Improvements

| Aspect | Before | After |
|--------|--------|-------|
| **Readability** | Long paragraph, hard to scan | Clear list format, easy to scan |
| **Visual Separation** | All text runs together | Each item on separate line |
| **Indentation** | No visual hierarchy | 1.5rem left indentation |
| **Cognitive Load** | High - must parse manually | Low - structure is clear |
| **Exam Experience** | Frustrating and confusing | Professional and clear |
| **Mobile Display** | Very cramped | Better organized |

---

## Implementation Details

### What Changed in Code

1. **Template File** (`question_list.html`)
   - Added: `{% load question_filters %}`
   - Modified: Applied filter to text fields: `{{ text|format_roman_numerals }}`

2. **New Filter Module** (`questions/templatetags/question_filters.py`)
   - Detects Roman numerals with regex
   - Wraps items in HTML tags
   - Inserts line breaks

3. **CSS** (`question_list.css`)
   - Added `.roman-item` class styling
   - Sets display to block
   - Adds left margin for indentation

### What Did NOT Change

❌ Database schema - no migrations needed
❌ Question content - stored exactly as before
❌ Views - no changes to business logic
❌ Templates structure - only filter application
❌ API responses - no changes

---

## User Experience Impact

### For Test Takers
- Easier to read and understand questions
- Less eye strain when scanning options
- Better focused attention on content
- Professional appearance

### For Content Creators
- No need to modify existing questions
- Automatic formatting of all similar patterns
- Can be disabled or modified easily
- Backward compatible

### For Developers
- Clean separation of concerns
- Reusable filter component
- Easy to test
- Can be extended to other patterns
