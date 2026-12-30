-- Each guide owns its page breaks and illustration sizes.
local source = pandoc.path.directory(PANDOC_SCRIPT_FILE)
local ref = assert(os.getenv("MQTTSUITE_DOC_REF"))
local guide = pandoc.path.filename(PANDOC_STATE.input_files[1]):gsub("%.md$", "")
local docs = pandoc.path.directory(PANDOC_STATE.input_files[1])
local application = pandoc.path.filename(pandoc.path.directory(docs))
if application == "mqttmcp" then
  dofile(docs .. "/src/" .. guide .. ".lua")
else
  labels = {}
  widths = {}
  columnWidth = 0.34
end
if labels and FORMAT == "latex" then
  dofile(source .. "/contents.lua")
end

function Table(element)
  if columnWidth and #element.colspecs == 2 then
    local left = columnWidth
    if optionWidth and #element.head.rows > 0 then
      local title = pandoc.utils.stringify(element.head.rows[1].cells[1].contents)
      if title == "mcp option" or title == "Option" then
        left = optionWidth
      end
    end

    element.colspecs = {{"AlignLeft", left}, {"AlignLeft", 1 - left}}
  end

  return element
end

function Image(image)
  if FORMAT == "latex" then
    image.attributes.width = string.format("%.1f%%", widths[image.src] or 96)
    image.src = image.src:gsub("%.svg$", ".pdf")
  else
    local _, svg = pandoc.mediabag.fetch(image.src)
    local description = svg:match("<desc[^>]*>(.-)</desc>")
    if description then
      image.caption = pandoc.read("<p>" .. description .. "</p>", "html").blocks[1].content
    end
  end

  return image
end

-- Preserve long literal values on one line in the printed code panel.
function CodeBlock(block)
  local result = block
  if FORMAT == "latex" then
    local longest = 0
    for line in block.text:gmatch("[^\n]+") do
      longest = math.max(longest, utf8.len(line))
    end

    if longest > 80 then
      local size = longest > 94 and "8" or "8.6"
      result = {
        pandoc.RawBlock("latex", string.format([[\begingroup\renewcommand{\GuideCodeSize}{\fontsize{%s}{10.8}\selectfont}]], size)),
        block,
        pandoc.RawBlock("latex", [[\endgroup]])
      }
    end
  end

  return result
end

-- Resolve companions from the manuscript location, independent of the build directory.
local function companion(path)
  local parts = {application, "docs"}
  for part in path:gmatch("[^/]+") do
    if part == ".." then
      assert(#parts > 0, "Outside the source tree: " .. path)
      table.remove(parts)
    elseif part ~= "." then
      parts[#parts + 1] = part
    end
  end

  return table.concat(parts, "/")
end

function Link(link)
  local result = link
  local path, fragment = link.target:match("^([^#]*)(.*)$")
  if path == "" then
    -- GitHub keeps numeric chapter prefixes. Pandoc starts IDs at the first letter.
    link.target = fragment:gsub("^#%d+%-", "#")
    if FORMAT == "latex" and guide == "user-guide" then
      result = {link, pandoc.RawInline("latex", "~(p.~\\pageref*{" .. link.target:sub(2) .. "})")}
    end
  elseif not path:match("^%a+:") then
    local file = companion(path)
    local kind = path:match("/$") and "tree" or "blob"
    link.target = "https://github.com/SNodeC/mqttsuite/" .. kind .. "/" .. ref .. "/" .. file .. fragment
    if FORMAT == "latex" then
      local chapter = fragment:match("^#(%d+)%-")
      local locator = chapter and ", ch. " .. chapter or ""
      if fragment ~= "" and fragment ~= "#banner" and not chapter then
        locator = ", " .. fragment:sub(2):gsub("%-", " ")
      end
      result = {link, pandoc.RawInline("latex", " {\\footnotesize\\color{soft}(\\nolinkurl{" .. file .. "}" .. locator .. ")}")}
    elseif path == "quickstart.md" or path:match("^[%w%-]+%-guide%.md$") then
      link.target = path:gsub("%.md$", ".html") .. fragment:gsub("^#%d+%-", "#")
    end
  end

  return result
end
