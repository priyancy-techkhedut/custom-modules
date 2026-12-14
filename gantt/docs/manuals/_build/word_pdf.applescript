-- Open a .docx in Microsoft Word, refresh its table of contents and fields, save it in place
-- and print it to PDF:  osascript word_pdf.applescript in.docx out.pdf
on run argv
	set inPath to item 1 of argv
	set pdfPath to item 2 of argv
	with timeout of 1800 seconds
	tell application "Microsoft Word"
		set display alerts to alerts none
		open file name inPath
		delay 2
		set docName to name of active document
		set theDoc to document docName
		repeat with i from 1 to (count of tables of contents of theDoc)
			update (table of contents i of theDoc)
		end repeat
		update fields (text object of theDoc)
		repeat with i from 1 to (count of tables of contents of theDoc)
			update (table of contents i of theDoc)
		end repeat
		save theDoc
		-- Word can still be busy right after the save: retry the PDF a few times
		repeat with attempt from 1 to 5
			try
				delay 2
				save as (document docName) file name pdfPath file format format PDF
				exit repeat
			on error errText
				if attempt is 5 then error errText
			end try
		end repeat
		close (document docName) saving no
	end tell
	end timeout
end run
