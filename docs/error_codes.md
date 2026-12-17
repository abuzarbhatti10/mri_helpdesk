# Error codes
| Situation | HTTP status |
|---|---|
| Wrong file type, for example a PDF sent to /predict | 415 |
| Image larger than 5 MB | 413 |
| Image cannot be read, for example a text file renamed to scan.jpg | 400 |
| A required field is missing, for example /analyze without the note | 422 |

The size limit is 5 MB and it is fixed in this release. The team has not announced any change.
Check the status code first, then the message in the response body.
