# Privacy and masking
The /analyze endpoint masks personal data in the clinical note before it returns it.
A CNIC number is replaced by [CNIC]. A phone number is replaced by [PHONE].
The masked note is the only version that is returned or logged. Do not put patient names in
free text if you can avoid it. Images are processed in memory for the request.
