import docx

def doc_inplace(infilename, outfilename, function):
    try:
        doc = docx.Document(infilename)
    except Exception as e:
        print(e)
        return False
    
    for p in doc.paragraphs:
        for run in p.runs:
            if run.text.split():
                run.text = function(run.text)
    
    for t in doc.tables:
        for row in t.rows:
            for cells in row.cells:
                for p in cells.paragraphs:
                    for run in p.runs:
                        if run.text.split():
                            run.text = function(run.text)
    doc.save(outfilename)
    print(f"Document Saved! to {outfilename}")
    return True

    