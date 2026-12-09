import win32com.client
import os
import sys

def combine_docx_to_pdf(folder_path, output_filename):
    print(f"Starting combination of .docx files in {folder_path}...")
    
    try:
        word = win32com.client.Dispatch("Word.Application")
    except Exception as e:
        print(f"Error: Could not start Word Application. {e}")
        return

    word.Visible = False
    
    try:
        # Create a new document
        main_doc = word.Documents.Add()
        
        # Get all .docx files, excluding any temp files (starting with ~$)
        files = [f for f in os.listdir(folder_path) if f.lower().endswith(".docx") and not f.startswith("~$")]
        files.sort()
        
        if not files:
            print("No .docx files found in the specified directory.")
            main_doc.Close(False)
            word.Quit()
            return

        print(f"Found {len(files)} files. Merging...")
        
        for i, file_name in enumerate(files):
            file_path = os.path.abspath(os.path.join(folder_path, file_name))
            print(f"Processing: {file_name}")
            
            # Get the range at the end of the main document
            # Subtract 1 to stay before the final paragraph mark if we want to be precise, 
            # but for InsertFile, appending at the end is usually fine.
            range_end = main_doc.Range(main_doc.Content.End - 1, main_doc.Content.End - 1)
            
            if i > 0:
                # Add a page break between documents (wdPageBreak = 7)
                range_end.InsertBreak(7)
                range_end = main_doc.Range(main_doc.Content.End - 1, main_doc.Content.End - 1)
                
            range_end.InsertFile(file_path)
            
        # Save as PDF (wdExportFormatPDF = 17)
        output_path = os.path.abspath(os.path.join(folder_path, output_filename))
        print(f"Exporting to: {output_path}")
        
        if os.path.exists(output_path):
            try:
                os.remove(output_path)
            except Exception as e:
                print(f"Warning: Could not remove existing file. {e}")

        # ExportAsFixedFormat(OutputFileName, ExportFormat, OpenAfterExport, OptimizeFor, Range, From, To, Item, IncludeDocProps, KeepIRM, CreateBookmarks, DocStructureTags, BitmapMissingFonts, UseISO19005_1)
        main_doc.ExportAsFixedFormat(output_path, 17)
        print("Successfully created PDF.")
        
    except Exception as e:
        print(f"An error occurred during processing: {e}")
    finally:
        try:
            main_doc.Close(False)
        except:
            pass
        word.Quit()

if __name__ == "__main__":
    folder = r"C:\K"
    output = "combined.pdf"
    combine_docx_to_pdf(folder, output)
