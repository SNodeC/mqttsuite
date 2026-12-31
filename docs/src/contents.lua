-- The chapter guides share a contents page and running chapter titles.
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
  for index, block in ipairs(doc.blocks) do
    if block.t == "Header" and block.level > 1 and (chapter > 0 or block.identifier == chapters[1].id) then
      if chapter == 0 then
        if separateContentsPage then
          latex([[\clearpage]])
        end
        latex([[\vspace{6pt}\par{\sffamily\large\bfseries\color{teal}Contents\par}\vspace{3pt}\begingroup\small\setlength{\parskip}{0pt}]])
        for number, item in ipairs(chapters) do
          if labels[number] then
            latex([[\vspace{7pt}\hrule height .2pt\vspace{4pt}]])
          end
          latex(string.format([[\contentsrow{%s}{%02d}{%s}{%s}]], labels[number] or "", number, item.id, item.title))
        end
        latex([[\endgroup]])
      end

      if block.level == 2 then
        latex([[\clearpage]])
        chapter = chapter + 1
        latex(string.format([[\fancyhead[R]{\small\color{soft}%d.\enspace %s}]], chapter, chapters[chapter].title))
      else
        local space = 11
        for offset = 1, 3 do
          local following = doc.blocks[index + offset]
          if following and following.t == "CodeBlock" then
            local _, lines = following.text:gsub("\n", "")
            space = math.max(space, math.min(40, lines + 8 + offset * 3))
          elseif following and following.t == "BlockQuote" then
            local lines = math.ceil(#pandoc.utils.stringify(following) / 74)
            space = math.max(space, math.min(40, lines + 14))
          elseif following and following.t == "Figure" and offset <= 2 then
            space = math.max(space, 25)
          end
        end
        latex(string.format([[\Needspace{%d\baselineskip}]], space))
      end
    end
    local nextBlock = doc.blocks[index + 1]
    local previous = doc.blocks[index - 1]
    if nextBlock and nextBlock.t == "RawBlock" and nextBlock.text:match("^<!%-%- quote:") then
      nextBlock = doc.blocks[index + 2]
    end
    if block.t == "Para" and nextBlock and nextBlock.t == "BlockQuote" then
      local lines = math.ceil((#pandoc.utils.stringify(block) + #pandoc.utils.stringify(nextBlock)) / 74)
      latex(string.format([[\Needspace{%d\baselineskip}]], math.min(40, lines + 6)))
    elseif block.t == "Para" and previous and previous.t ~= "Header" and nextBlock and nextBlock.t == "CodeBlock" then
      local _, lines = nextBlock.text:gsub("\n", "")
      local lead = math.ceil(#pandoc.utils.stringify(block) / 75)
      latex(string.format([[\Needspace{%d\baselineskip}]], math.min(37, lines + lead + 4)))
    end
    result:insert(block)
  end
  doc.blocks = result

  return doc
end
