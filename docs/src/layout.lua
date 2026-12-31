-- Keep the preview and print edition on the same accessible HTML document.
local ref = assert(os.getenv("MQTTSUITE_DOC_REF"))
local guide = pandoc.path.filename(PANDOC_STATE.input_files[1]):gsub("%.md$", "")
local docs = pandoc.path.directory(PANDOC_STATE.input_files[1])
local application = pandoc.path.filename(pandoc.path.directory(docs))
if application == "mqttmcp" then
  dofile(docs .. "/src/" .. guide .. ".lua")
else
  widths = {}
  columnWidth = 0.34
end

function Header(heading)
  if labels and heading.level == 2 then
    local number = tonumber(pandoc.utils.stringify(heading.content):match("^(%d+)%."))
    heading.attributes["data-group"] = labels[number] or ""
  end

  return heading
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
  local _, svg = pandoc.mediabag.fetch(image.src)
  local description = svg:match("<desc[^>]*>(.-)</desc>")
  if description then
    image.caption = pandoc.read("<p>" .. description .. "</p>", "html").blocks[1].content
  end
  image.attributes.style = string.format("--width: %.1f%%", widths[image.src] or 96)

  return image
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
  local path, fragment = link.target:match("^([^#]*)(.*)$")
  if path == "" then
    link.target = fragment:gsub("^#%d+%-", "#")
  elseif not path:match("^%a+:") then
    local kind = path:match("/$") and "tree" or "blob"
    link.target = "https://github.com/SNodeC/mqttsuite/" .. kind .. "/" .. ref .. "/" .. companion(path) .. fragment
    if path == "quickstart.md" or path:match("^[%w%-]+%-guide%.md$") then
      link.attributes["data-print"] = link.target
      link.target = path:gsub("%.md$", ".html") .. fragment:gsub("^#%d+%-", "#")
    end
  end

  return link
end
