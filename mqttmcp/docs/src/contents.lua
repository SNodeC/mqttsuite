-- Operator and System share a contents page and running chapter titles.
function Pandoc(doc)
  local chapters = {}
  for _, block in ipairs(doc.blocks) do
    if block.t == "Header" and block.level == 2 then
      local title = pandoc.utils.stringify(block.content):match("^%d+%. (.+)$")
      if title then
        chapters[#chapters + 1] = {id = block.identifier, title = title}
      end
    end
  end

  local result = pandoc.List()
  local function latex(text)
    result:insert(pandoc.RawBlock("latex", text))
  end

  local chapter = 0
  for _, block in ipairs(doc.blocks) do
    if block.t == "Header" and block.level > 1 and (chapter > 0 or block.identifier == chapters[1].id) then
      if chapter == 0 then
        latex([[\vspace{6pt}\par{\sffamily\large\bfseries\color{teal}Contents\par}\vspace{3pt}\begingroup\small\setlength{\parskip}{0pt}]])
        for number, item in ipairs(chapters) do
          if labels[number] then
            latex([[\vspace{7pt}\hrule height .2pt\vspace{4pt}]])
          end
          latex(string.format([[\contentsrow{%s}{%02d}{%s}{%s}]], labels[number] or "", number, item.id, item.title))
        end
        latex([[\endgroup]])
      end

      latex([[\clearpage]])
      if block.level == 2 then
        chapter = chapter + 1
        latex(string.format([[\fancyhead[R]{\small\color{soft}%d.\enspace %s}]], chapter, chapters[chapter].title))
      end
    end
    result:insert(block)
  end
  doc.blocks = result

  return doc
end
